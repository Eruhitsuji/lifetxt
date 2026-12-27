"""Bounded PBM P4 rendering for small monochrome display clients."""

from __future__ import annotations

import importlib.resources
import threading
import unicodedata
from contextlib import ExitStack


MIN_DIMENSION = 16
MAX_DIMENSION = 1024
MAX_PIXELS = 320_000
MAX_MARGIN = 64
MAX_CONCURRENT_RENDERS = 2

_render_slots = threading.BoundedSemaphore(MAX_CONCURRENT_RENDERS)


class DisplayRendererUnavailable(RuntimeError):
    """The optional renderer or its packaged fonts are unavailable."""


class DisplayRenderBusy(RuntimeError):
    """All bounded image-render slots are currently occupied."""


def validate_geometry(
    width: object, height: object, margin: object = 8
) -> tuple[int, int, int]:
    """Validate geometry before any image allocation."""
    parsed_width = _bounded_integer(width, "width", MIN_DIMENSION, MAX_DIMENSION)
    parsed_height = _bounded_integer(height, "height", MIN_DIMENSION, MAX_DIMENSION)
    parsed_margin = _bounded_integer(margin, "margin", 0, MAX_MARGIN)
    if parsed_width * parsed_height > MAX_PIXELS:
        raise ValueError("display image pixel limit exceeded.")
    # A large but valid margin must not collapse a small requested canvas.
    parsed_margin = min(
        parsed_margin, max(0, (min(parsed_width, parsed_height) - 1) // 4)
    )
    return parsed_width, parsed_height, parsed_margin


def _bounded_integer(value: object, name: str, low: int, high: int) -> int:
    if isinstance(value, bool):
        raise ValueError("%s must be an integer from %d to %d." % (name, low, high))
    try:
        result = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s must be an integer from %d to %d." % (name, low, high))
    if str(result) != str(value).strip() or not low <= result <= high:
        raise ValueError("%s must be an integer from %d to %d." % (name, low, high))
    return result


def pack_pbm(image: object) -> bytes:
    """Encode a Pillow mode-1 image as PBM P4 (MSB first, one means black)."""
    try:
        width, height = image.size  # type: ignore[attr-defined]
        pixels = image.load()  # type: ignore[attr-defined]
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("a two-dimensional Pillow image is required.") from exc
    if not isinstance(width, int) or not isinstance(height, int):
        raise ValueError("a two-dimensional Pillow image is required.")
    if width < 1 or height < 1 or width * height > MAX_PIXELS:
        raise ValueError("display image pixel limit exceeded.")

    row_bytes = (width + 7) // 8
    raster = bytearray(row_bytes * height)
    for y in range(height):
        offset = y * row_bytes
        for x in range(width):
            if pixels[x, y] == 0:
                raster[offset + x // 8] |= 0x80 >> (x % 8)
    return ("P4\n%d %d\n" % (width, height)).encode("ascii") + bytes(raster)


def render_pbm(
    snapshot: dict,
    settings: dict,
    width: object,
    height: object,
    margin: object = 8,
    language: str = "en",
) -> bytes:
    """Render a bounded display snapshot and return PBM P4 bytes.

    The layout intentionally uses one-line rows. Font size scales with canvas
    geometry and long rows end in an ellipsis rather than overflowing or
    causing unbounded layout work.
    """
    canvas_width, canvas_height, canvas_margin = validate_geometry(
        width, height, margin
    )
    if language not in ("en", "ja"):
        raise ValueError("language must be en or ja.")
    if not _render_slots.acquire(blocking=False):
        raise DisplayRenderBusy("display renderer is busy.")

    try:
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError as exc:
            raise DisplayRendererUnavailable("Pillow is not installed.") from exc

        font_root = importlib.resources.files("lifetxt").joinpath("fonts")
        try:
            with ExitStack() as stack:
                jp_path = stack.enter_context(
                    importlib.resources.as_file(
                        font_root.joinpath("NotoSansJP-Regular.ttf")
                    )
                )
                symbols_path = stack.enter_context(
                    importlib.resources.as_file(
                        font_root.joinpath("NotoSansSymbols2-Regular.ttf")
                    )
                )
                scale = min(canvas_width / 240.0, canvas_height / 320.0)
                body_size = max(7, min(30, round(14 * scale)))
                heading_size = max(7, min(32, round(16 * scale)))
                small_size = max(7, min(24, round(11 * scale)))
                body_font = ImageFont.truetype(str(jp_path), body_size)
                heading_font = ImageFont.truetype(str(jp_path), heading_size)
                small_font = ImageFont.truetype(str(jp_path), small_size)
                symbol_body_font = ImageFont.truetype(str(symbols_path), body_size)
                symbol_heading_font = ImageFont.truetype(
                    str(symbols_path), heading_size
                )
                symbol_small_font = ImageFont.truetype(str(symbols_path), small_size)
                return _render_with_fonts(
                    Image,
                    ImageDraw,
                    snapshot,
                    settings,
                    canvas_width,
                    canvas_height,
                    canvas_margin,
                    language,
                    body_font,
                    heading_font,
                    small_font,
                    symbol_body_font,
                    symbol_heading_font,
                    symbol_small_font,
                )
        except DisplayRendererUnavailable:
            raise
        except (OSError, ValueError) as exc:
            raise DisplayRendererUnavailable(
                "display font resources are unavailable."
            ) from exc
    finally:
        _render_slots.release()


def _render_with_fonts(
    Image,
    ImageDraw,
    snapshot,
    settings,
    width,
    height,
    margin,
    language,
    body_font,
    heading_font,
    small_font,
    symbol_body_font,
    symbol_heading_font,
    symbol_small_font,
):
    labels = (
        {
            "title": "lifetxt 表示",
            "event": "次の予定",
            "statuses": "現在の状態",
            "tasks": "次のアクション",
            "empty_event": "今後の予定はありません",
            "empty_status": "状態はありません",
            "empty_tasks": "次のアクションはありません",
            "updated": "更新",
        }
        if language == "ja"
        else {
            "title": "lifetxt Display",
            "event": "Next event",
            "statuses": "Current status",
            "tasks": "Next actions",
            "empty_event": "No upcoming event",
            "empty_status": "No active status",
            "empty_tasks": "No next actions",
            "updated": "Updated",
        }
    )
    elements = set(settings.get("elements", ()))
    image = Image.new("1", (width, height), 1)
    draw = ImageDraw.Draw(image)
    right = max(margin, width - margin)
    content_width = max(0, right - margin)
    scale = min(width / 240.0, height / 320.0)
    body_line = max(9, round(max(7, body_font.size) * 1.35))
    heading_line = max(9, round(max(7, heading_font.size) * 1.3))
    small_line = max(9, round(max(7, small_font.size) * 1.3))
    y = margin

    def draw_line(text, font, symbol_font, x, top, max_width, line_height):
        clipped = _clip_text(text, font, symbol_font, max_width)
        _draw_text(draw, clipped, x, top, font, symbol_font)
        return top + line_height

    title = str(settings.get("title") or labels["title"]) if "title" in elements else ""
    clock = _clock(snapshot.get("evaluated_at")) if "clock" in elements else ""
    if title or clock:
        clock_width = _text_width(clock, small_font, symbol_small_font) if clock else 0
        gap = max(2, round(4 * scale)) if clock else 0
        title_width = max(0, content_width - clock_width - gap)
        draw_line(
            title,
            heading_font,
            symbol_heading_font,
            margin,
            y,
            title_width,
            heading_line,
        )
        if clock and clock_width <= content_width:
            _draw_text(
                draw,
                _clip_text(clock, small_font, symbol_small_font, clock_width),
                max(margin, right - clock_width),
                y,
                small_font,
                symbol_small_font,
            )
        y += heading_line

    if "date" in elements:
        y = draw_line(
            str(snapshot.get("date") or ""),
            small_font,
            symbol_small_font,
            margin,
            y,
            content_width,
            small_line,
        )

    sections = []
    if "next_event" in elements:
        event = snapshot.get("next_event")
        event_text = (
            " · ".join(
                str(value)
                for value in ((event or {}).get("when"), (event or {}).get("title"))
                if value
            )
            if event
            else labels["empty_event"]
        )
        sections.append((labels["event"], [event_text]))
    if "statuses" in elements:
        rows = [
            "%s: %s" % (row.get("person") or "self", row.get("state") or "")
            for row in snapshot.get("statuses", ())
        ]
        sections.append((labels["statuses"], rows or [labels["empty_status"]]))
    if "tasks" in elements:
        rows = []
        for row in snapshot.get("tasks", ()):
            text = str(row.get("title") or "")
            if row.get("due"):
                text = "%s · %s" % (text, row["due"])
            rows.append(text)
        sections.append((labels["tasks"], rows or [labels["empty_tasks"]]))

    footer = ""
    if "updated" in elements:
        minute = _clock(snapshot.get("evaluated_at"))
        footer = (labels["updated"] + " " + minute).strip()
    footer_height = small_line if footer else 0
    section_height = max(1, height - margin - footer_height - y)
    if footer and height >= margin + footer_height:
        _draw_text(
            draw,
            _clip_text(footer, small_font, symbol_small_font, content_width),
            margin,
            max(y, height - margin - footer_height),
            small_font,
            symbol_small_font,
        )

    active_sections = [section for section in sections if section[1]]
    if active_sections and content_width > 0:
        slots = max(
            0, (section_height - len(active_sections) * heading_line) // body_line
        )
        visible_count = min(len(active_sections), slots)
        if visible_count:
            # Give each visible section one row, then distribute remaining rows
            # round-robin so a long task list cannot hide the other sections.
            visible = active_sections[:visible_count]
            budgets = [1] * visible_count
            remaining = slots - visible_count
            while remaining:
                changed = False
                for index, (_heading, rows) in enumerate(visible):
                    if budgets[index] < len(rows):
                        budgets[index] += 1
                        remaining -= 1
                        changed = True
                        if not remaining:
                            break
                if not changed:
                    break
            for index, (heading, rows) in enumerate(visible):
                if y + heading_line > height - margin - footer_height:
                    break
                y = draw_line(
                    heading,
                    small_font,
                    symbol_small_font,
                    margin,
                    y,
                    content_width,
                    heading_line,
                )
                for row in rows[: budgets[index]]:
                    if y + body_line > height - margin - footer_height:
                        break
                    y = draw_line(
                        str(row),
                        body_font,
                        symbol_body_font,
                        margin,
                        y,
                        content_width,
                        body_line,
                    )

    return pack_pbm(image)


def _clock(value: object) -> str:
    if not isinstance(value, str):
        return ""
    try:
        from datetime import datetime

        return datetime.fromisoformat(value).strftime("%H:%M")
    except ValueError:
        return ""


def _font_for(character, regular_font, symbol_font):
    category = unicodedata.category(character)
    return symbol_font if category.startswith("S") else regular_font


def _text_width(text, regular_font, symbol_font):
    return sum(
        _font_for(char, regular_font, symbol_font).getlength(char) for char in text
    )


def _clip_text(text, regular_font, symbol_font, max_width):
    if max_width <= 0:
        return ""
    value = " ".join(str(text).split())
    if _text_width(value, regular_font, symbol_font) <= max_width:
        return value
    ellipsis = "…"
    ellipsis_width = _text_width(ellipsis, regular_font, symbol_font)
    output = []
    width = 0.0
    for character in value:
        char_width = _text_width(character, regular_font, symbol_font)
        if width + char_width + ellipsis_width > max_width:
            break
        output.append(character)
        width += char_width
    return "".join(output) + (ellipsis if ellipsis_width <= max_width else "")


def _draw_text(draw, text, x, y, regular_font, symbol_font):
    for character in text:
        font = _font_for(character, regular_font, symbol_font)
        draw.text((x, y), character, font=font, fill=0)
        x += font.getlength(character)
