"""Byte-level and API contract tests for the PBM display image endpoint."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock


class DisplayImageRendererTests(unittest.TestCase):
    def test_pbm_p4_header_polarity_order_and_odd_row_padding(self):
        try:
            from PIL import Image
        except ImportError as exc:
            self.skipTest("Pillow display-image extra is unavailable: %s" % exc)
        from lifetxt.display_image import pack_pbm

        image = Image.new("1", (9, 2), 1)
        image.putpixel((0, 0), 0)
        image.putpixel((8, 1), 0)

        payload = pack_pbm(image)

        self.assertEqual(b"P4\n9 2\n", payload[:7])
        self.assertEqual(bytes((0x80, 0x00, 0x00, 0x80)), payload[7:])
        self.assertEqual(7 + 4, len(payload))

    def test_renderer_produces_exact_240_by_320_japanese_frame_deterministically(self):
        try:
            import PIL  # noqa: F401
        except ImportError as exc:
            self.skipTest("Pillow display-image extra is unavailable: %s" % exc)
        from lifetxt.display_image import render_pbm

        snapshot = {
            "revision": "r1",
            "evaluated_at": "2026-12-27T10:20:30+09:00",
            "date": "2026-12-27",
            "next_event": {"when": "11:00", "title": "予定を確認"},
            "statuses": [{"person": "自分", "state": "集中"}],
            "tasks": [{"title": "日本語のタスクを完了する", "due": "2026-12-28"}],
        }
        settings = {
            "title": "受付表示",
            "elements": [
                "title",
                "clock",
                "date",
                "next_event",
                "statuses",
                "tasks",
                "updated",
            ],
        }

        first = render_pbm(snapshot, settings, 240, 320, 8, "ja")
        second = render_pbm(snapshot, settings, 240, 320, 8, "ja")

        self.assertEqual(b"P4\n240 320\n", first[:11])
        self.assertEqual(11 + 9_600, len(first))
        self.assertEqual(first, second)
        self.assertTrue(any(first[11:]))

    def test_geometry_is_bounded_and_margin_is_clamped_on_small_canvas(self):
        from lifetxt.display_image import validate_geometry

        self.assertEqual((240, 320, 8), validate_geometry("240", "320", "8"))
        self.assertEqual((16, 16, 3), validate_geometry("16", "16", "64"))
        for width, height, margin in ((15, 320, 8), (1024, 1024, 0), (240, 320, True)):
            with self.subTest(width=width, height=height, margin=margin):
                with self.assertRaises(ValueError):
                    validate_geometry(width, height, margin)

    def test_renderer_rejects_a_third_concurrent_render_before_allocation(self):
        from lifetxt import display_image

        with mock.patch.object(
            display_image, "_render_slots", threading.BoundedSemaphore(0)
        ):
            with self.assertRaises(display_image.DisplayRenderBusy):
                display_image.render_pbm({}, {"elements": []}, 240, 320)

    def test_renderer_reports_missing_pillow_extra(self):
        from lifetxt import display_image

        real_import = __import__

        def reject_pillow(name, *args, **kwargs):
            if name == "PIL":
                raise ImportError("simulated missing optional extra")
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=reject_pillow):
            with self.assertRaises(display_image.DisplayRendererUnavailable):
                display_image.render_pbm({}, {"elements": []}, 240, 320)


class DisplayImageApiTests(unittest.TestCase):
    def _client(self, directory, token="display-test-token"):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest("FastAPI test client is unavailable: %s" % exc)
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        path = Path(directory, "life.txt")
        path.write_text(
            '[ ] T "日本語の表示タスク"\n[ ] T "次のタスク"\n',
            encoding="utf-8",
        )
        config = {"api": {"token": token}, "web": {"language": "ja"}}
        return TestClient(
            create_app([str(path)], writable_path=str(path), config=config)
        )

    def test_route_authenticates_and_returns_pbm_with_etag_and_private_revalidation(
        self,
    ):
        with tempfile.TemporaryDirectory() as directory:
            client = self._client(directory)
            url = "/api/display/v1/image.pbm?width=240&height=320&show=title,tasks&lang=ja"

            with mock.patch(
                "lifetxt.display_image.render_pbm",
                return_value=b"P4\n240 320\n" + bytes(9_600),
            ) as render:
                unauthorized = client.get(url)
                response = client.get(
                    url, headers={"Authorization": "Bearer display-test-token"}
                )
            render.assert_called_once()

            self.assertEqual(401, unauthorized.status_code)
            self.assertEqual(200, response.status_code)
            self.assertEqual(
                "image/x-portable-bitmap", response.headers["content-type"]
            )
            self.assertEqual("private, no-cache", response.headers["cache-control"])
            self.assertEqual("Authorization, Cookie", response.headers["vary"])
            self.assertEqual(
                len(response.content), int(response.headers["content-length"])
            )
            self.assertEqual(b"P4\n240 320\n", response.content[:11])
            self.assertEqual(9_600, len(response.content) - 11)
            self.assertRegex(
                response.headers["etag"], r'^"display-image-v1-[0-9a-f]{64}"$'
            )

            with mock.patch("lifetxt.display_image.render_pbm") as render:
                cached = client.get(
                    url,
                    headers={
                        "Authorization": "Bearer display-test-token",
                        "If-None-Match": response.headers["etag"],
                    },
                )
            self.assertEqual(304, cached.status_code)
            render.assert_not_called()

    def test_route_rejects_bad_geometry_scope_and_elements_before_rendering(self):
        with tempfile.TemporaryDirectory() as directory:
            client = self._client(directory)
            headers = {"Authorization": "Bearer display-test-token"}
            for query in (
                "width=1024&height=1024",
                "width=15&height=320",
                "width=240&height=320&show=not-an-element",
                "width=240&height=320&lang=xx",
            ):
                with self.subTest(query=query):
                    response = client.get(
                        "/api/display/v1/image.pbm?" + query, headers=headers
                    )
                    self.assertEqual(400, response.status_code)
                    self.assertEqual(
                        "INVALID_DISPLAY_IMAGE_REQUEST", response.json()["error"]
                    )

    def test_missing_optional_renderer_returns_safe_unavailable_error(self):
        from lifetxt.display_image import DisplayRendererUnavailable

        with tempfile.TemporaryDirectory() as directory:
            client = self._client(directory)
            with mock.patch(
                "lifetxt.display_image.render_pbm",
                side_effect=DisplayRendererUnavailable(
                    "private detail must not escape"
                ),
            ):
                response = client.get(
                    "/api/display/v1/image.pbm?width=240&height=320",
                    headers={"Authorization": "Bearer display-test-token"},
                )
            self.assertEqual(503, response.status_code)
            self.assertEqual("DISPLAY_IMAGE_UNAVAILABLE", response.json()["error"])
            self.assertNotIn("private detail", response.text)


if __name__ == "__main__":
    unittest.main()
