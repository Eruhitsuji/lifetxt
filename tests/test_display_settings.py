import unittest

from lifetxt.display_settings import (
    DEFAULT_ELEMENTS,
    DEFAULT_SETTINGS,
    invalid_display_paths,
    resolve_display_settings,
)


class DisplaySettingsTests(unittest.TestCase):
    def test_defaults_preserve_the_existing_display(self):
        settings = resolve_display_settings({})
        self.assertEqual(DEFAULT_ELEMENTS, settings["elements"])
        self.assertEqual(300, settings["refresh_seconds"])
        self.assertEqual(5, settings["task_limit"])
        self.assertEqual(7, settings["horizon_days"])
        self.assertEqual("auto", settings["scroll_mode"])
        self.assertEqual(DEFAULT_SETTINGS["title"], settings["title"])

    def test_url_overrides_configuration_for_this_request(self):
        config = {
            "web": {
                "display": {
                    "title": "Configured",
                    "elements": ["clock", "tasks"],
                    "refresh_seconds": 600,
                    "task_limit": 4,
                    "horizon_days": 9,
                    "scroll_mode": "auto",
                }
            }
        }
        settings = resolve_display_settings(
            config,
            {
                "show": "title,tasks,tasks",
                "title": "Lobby <display>",
                "refresh": "120",
                "limit": "2",
                "horizon": "3",
                "scroll": "fit",
            },
        )
        self.assertEqual(["title", "tasks"], settings["elements"])
        self.assertEqual("Lobby <display>", settings["title"])
        self.assertEqual(120, settings["refresh_seconds"])
        self.assertEqual(2, settings["task_limit"])
        self.assertEqual(3, settings["horizon_days"])
        self.assertEqual("fit", settings["scroll_mode"])

    def test_invalid_options_are_rejected(self):
        for params in (
            {"show": "clock,unknown"},
            {"refresh": "29"},
            {"limit": "9"},
            {"horizon": "15"},
            {"scroll": "hidden"},
            {"title": "x" * 81},
        ):
            with self.subTest(params=params), self.assertRaises(ValueError):
                resolve_display_settings({}, params)

    def test_invalid_config_is_reported(self):
        self.assertEqual(
            ["web.display"],
            invalid_display_paths(
                {"web": {"display": {"refresh_seconds": 1}}}
            ),
        )
        self.assertEqual([], invalid_display_paths({"web": {"display": {}}}))


if __name__ == "__main__":
    unittest.main()
