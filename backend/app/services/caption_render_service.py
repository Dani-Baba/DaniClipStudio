
"""DaniClip Studio - Configurable ASS caption rendering."""

from pathlib import Path
from typing import Any, Mapping, Sequence
import re


DEFAULT_CAPTION_CONFIG = {
    "animation": "pop",
    "font": "Poppins ExtraBold",
    "font_size": 72,
    "primary_color": "#FFFFFF",
    "highlight_color": "#FF7A00",
    "key_color": "#FFFFFF",
    "outline_width": 3,
    "outline_color": "#000000",
    "shadow_enabled": True,
    "shadow_strength": 2,
    "words_per_group": 3,
    "uppercase": True,
    "pop_scale": 112,
    "position": "bottom",
    "background_enabled": False,
    "background_color": "#241A38",
    "background_opacity": 88,
}

MULTICOLOR_PALETTE = (
    "#FF4D6D",
    "#38BDF8",
    "#A3E635",
    "#FBBF24",
    "#C084FC",
    "#FB923C",
)

HORIZONTAL_SAFE_MARGIN = 0.08
MIN_AUTO_FONT_SIZE = 48
MAX_AUTO_FONT_SIZE = 200


def _safe_number(value: Any, default: float = 0) -> float:
    try:
        number = float(value)
        if number != number or abs(number) == float("inf"):
            return default
        return number
    except (TypeError, ValueError):
        return default


def _ass_color(value: str, alpha: int = 0) -> str:
    if not isinstance(value, str):
        value = "#FFFFFF"

    value = value.strip().lstrip("#")

    if not re.fullmatch(r"[0-9a-fA-F]{6}", value):
        value = "FFFFFF"

    red, green, blue = value[:2], value[2:4], value[4:6]
    alpha = max(0, min(255, int(alpha)))

    return f"&H{alpha:02X}{blue}{green}{red}".upper()


def _ass_timestamp(seconds: float) -> str:
    total = round(max(0.0, seconds) * 100)
    hours, remainder = divmod(total, 360000)
    minutes, remainder = divmod(remainder, 6000)
    seconds, centiseconds = divmod(remainder, 100)

    return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"


def _escape_ass_text(value: str) -> str:
    value = str(value).replace("\\", r"\\")
    value = value.replace("{", r"\{").replace("}", r"\}")
    value = value.replace("\n", " ").replace("\r", " ")
    return value.strip()


def _get_word_value(word: Any, *names: str, default=None):
    for name in names:
        if isinstance(word, Mapping):
            if name in word:
                return word[name]
        elif hasattr(word, name):
            return getattr(word, name)

    return default


def _normalize_words(
    words: Sequence[Any],
    clip_start: float,
    clip_end: float,
) -> list[dict]:
    normalized = []

    for item in words:
        text = _get_word_value(item, "word", "text", default="")

        if not isinstance(text, str) or not text.strip():
            continue

        start = _safe_number(
            _get_word_value(item, "start_time", "start", default=0), -1
        )
        end = _safe_number(
            _get_word_value(item, "end_time", "end", default=0), -1
        )

        if start < 0 or end <= start:
            continue

        if end <= clip_start or start >= clip_end:
            continue

        clipped_start = max(start, clip_start) - clip_start
        clipped_end = min(end, clip_end) - clip_start

        if clipped_end <= clipped_start:
            continue

        normalized.append({
            "text": text.strip(),
            "start": clipped_start,
            "end": clipped_end,
        })

    normalized.sort(key=lambda item: item["start"])
    return normalized


def _group_words(words: list[dict], maximum: int) -> list[list[dict]]:
    maximum = max(1, min(12, int(maximum or 3)))
    groups = []
    current = []

    for word in words:
        current.append(word)

        if (
            len(current) >= maximum
            or re.search(r"[.!?,;:]$", word["text"])
        ):
            groups.append(current)
            current = []

    if current:
        groups.append(current)

    return groups


def _group_pop_words(
    words: list[dict],
    maximum: int,
    font_size: int,
    available_width: int,
    uppercase: bool = True,
) -> list[list[dict]]:
    """Create compact Pop caption groups, normally 2-3 words."""

    if not words:
        return []

    maximum = max(2, min(4, int(maximum or 4)))
    available_width = max(1, available_width)

    groups = []
    current = []
    current_width = 0.0
    spacing_width = _estimate_text_width("  ", font_size)

    for word in words:
        word_text = (
            word["text"].upper() if uppercase else word["text"]
        )
        word_width = _estimate_text_width(word_text, font_size)

        candidate_width = (
            word_width
            if not current
            else current_width + spacing_width + word_width
        )

        if current and (
            candidate_width > available_width
            or len(current) >= maximum
        ):
            groups.append(current)
            current = []
            current_width = 0.0

        current.append(word)

        if len(current) == 1:
            current_width = word_width
        else:
            current_width += spacing_width + word_width

        if re.search(r"[.!?,;:]$", word["text"]):
            groups.append(current)
            current = []
            current_width = 0.0

    if current:
        groups.append(current)

    # Avoid a one-word final group when the previous group has 3 words.
    if (
        len(current) == 1
        and len(groups) >= 1
        and len(groups[-1]) == 3
    ):
        previous = groups[-1]
        moved_word = previous[-1]
        moved_text = (
            moved_word["text"].upper()
            if uppercase else moved_word["text"]
        )
        last_text = (
            current[0]["text"].upper()
            if uppercase else current[0]["text"]
        )
        combined_width = (
            _estimate_text_width(moved_text, font_size)
            + spacing_width
            + _estimate_text_width(last_text, font_size)
        )

        if combined_width <= available_width:
            current.insert(0, previous.pop())

    if current:
        groups.append(current)

    return groups


def _estimate_text_width(text: str, font_size: int) -> float:
    width_units = 0.0

    for char in text:
        if char.isspace():
            width_units += 0.34
        elif char in "ilI|!.,'":
            width_units += 0.34
        elif char in "MW@#%&":
            width_units += 0.92
        elif ord(char) > 0x2FFF:
            width_units += 1.0
        else:
            width_units += 0.62

    return width_units * font_size


def _group_box_words(
    words: list[dict],
    maximum: int,
    font_size: int,
    available_width: int,
) -> list[list[dict]]:
    """Split Box captions into compact, single-line horizontal groups."""

    maximum = max(1, min(12, int(maximum or 3)))
    available_width = max(1, available_width)

    groups = []
    current = []
    current_width = 0.0
    spacing_width = _estimate_text_width("  ", font_size)

    for word in words:
        word_width = _estimate_text_width(word["text"].upper(), font_size)

        candidate_width = (
            word_width
            if not current
            else current_width + spacing_width + word_width
        )

        if current and (
            candidate_width > available_width
            or len(current) >= maximum
        ):
            groups.append(current)
            current = []
            current_width = 0.0

        current.append(word)

        if len(current) == 1:
            current_width = word_width
        else:
            current_width += spacing_width + word_width

        if re.search(r"[.!?,;:]$", word["text"]):
            groups.append(current)
            current = []
            current_width = 0.0

    if current:
        groups.append(current)

    return groups


def _caption_position(position: str, height: int) -> tuple[int, int]:
    position = str(position or "bottom").lower()

    if position == "top":
        return 8, max(40, int(height * 0.08))

    if position == "center":
        return 5, 0

    return 2, max(55, int(height * 0.09))


def _prepare_caption_text(group: list[dict], uppercase: bool) -> list[str]:
    result = []

    for word in group:
        value = word["text"]

        if uppercase:
            value = value.upper()

        result.append(_escape_ass_text(value))

    return result


def _auto_fit_font_size(
    text: str,
    requested_size: int,
    available_width: int,
) -> int:
    requested_size = max(1, requested_size)
    available_width = max(1, available_width)

    estimated_width = _estimate_text_width(text, requested_size)

    if estimated_width <= available_width:
        return requested_size

    scale = available_width / max(1.0, estimated_width)

    return max(
        MIN_AUTO_FONT_SIZE,
        min(requested_size, int(requested_size * scale * 0.94)),
    )



def _make_pop_word_text(
    word: dict,
    display_text: str,
    group_start: float,
    pop_scale: int,
    primary_color: str = "#FFFFFF",
    highlight_color: str = "#FF7A00",
) -> str:
    """Create a smooth, soft-bounce Pop word animation."""

    delay_ms = max(0, round((word["start"] - group_start) * 1000))
    end_ms = max(delay_ms + 1, round((word["end"] - group_start) * 1000))

    primary_ass = _ass_color(primary_color)[4:]
    highlight_ass = _ass_color(highlight_color)[4:]

    # Smooth entrance and gentle bounce.
    fade_end = delay_ms + 90
    bounce_end = delay_ms + 190
    settle_end = delay_ms + 310

    soft_bounce = max(100, min(int(pop_scale * 0.95), 106))

    tags = (
        r"\alpha&HFF&"
        + rf"\1c&H{primary_ass}&"
        + r"\fscx88\fscy88"
        + rf"\t({delay_ms},{fade_end},\alpha&H00&)"
        + rf"\t({delay_ms},{bounce_end},\fscx{soft_bounce}\fscy{soft_bounce})"
        + rf"\t({bounce_end},{settle_end},\fscx100\fscy100)"
        + rf"\t({delay_ms},{fade_end},\1c&H{highlight_ass}&)"
        + rf"\t({end_ms},{end_ms + 120},\1c&H{primary_ass}&)"
    )

    return (
        "{" + tags + "}"
        + display_text
        + r"{\alpha&H00&\1c&H" + primary_ass + r"&\fscx100\fscy100}"
    )



def _make_box_word_text(
    word: dict,
    display_text: str,
    group_start: float,
    color: str,
    pop_scale: int,
) -> str:
    """Create a multicolor Box word with an individual pop animation."""

    delay_ms = max(0, round((word["start"] - group_start) * 1000))
    ass_word_color = _ass_color(color)[4:]

    appear_end = delay_ms + 1
    pop_end = delay_ms + 60
    settle_end = delay_ms + 130

    tags = (
        r"\alpha&HFF&"
        + rf"\1c&H{ass_word_color}&"
        + r"\fscx76\fscy76"
        + rf"\t({delay_ms},{appear_end},\alpha&H00&)"
        + rf"\t({delay_ms},{pop_end},\fscx{pop_scale}\fscy{pop_scale})"
        + rf"\t({pop_end},{settle_end},\fscx100\fscy100)"
    )

    return (
        "{"
        + tags
        + "}"
        + display_text
        + r"{\alpha&H00&\fscx100\fscy100}"
    )


def _box_background_geometry(
    line_widths: list[float],
    font_size: int,
    width: int,
    height: int,
    position: str,
) -> tuple[int, int, int, int]:
    """Calculate a compact background around one horizontal caption line."""

    content_width = max(line_widths, default=float(font_size))
    content_width *= 0.95

    padding_x = max(6, int(font_size * 0.14))
    padding_y = max(4, int(font_size * 0.10))
    line_height = max(1, int(font_size * 1.18))

    rectangle_width = min(
        max(1, width - 2),
        max(1, int(content_width + padding_x * 2)),
    )

    rectangle_height = min(
        max(1, height - 2),
        line_height + padding_y * 2,
    )

    left = (width - rectangle_width) // 2

    position = str(position or "bottom").lower()

    if position == "top":
        top = max(1, int(height * 0.08))
    elif position == "center":
        top = (height - rectangle_height) // 2
    else:
        bottom_margin = max(55, int(height * 0.09))
        top = height - bottom_margin - rectangle_height

    top = max(
        1,
        min(max(1, height - rectangle_height - 1), top),
    )

    return left, top, rectangle_width, rectangle_height


def _make_box_background(
    line_widths: list[float],
    font_size: int,
    width: int,
    height: int,
    position: str,
) -> str:
    """Draw a compact black rounded rectangle behind one caption line."""

    left, top, rectangle_width, rectangle_height = (
        _box_background_geometry(
            line_widths,
            font_size,
            width,
            height,
            position,
        )
    )

    radius = min(
        10,
        max(2, int(rectangle_height * 0.18)),
        max(2, int(rectangle_width * 0.08)),
    )

    k = radius * 0.55228475

    drawing = (
        f"m {radius} 0 "
        f"l {rectangle_width - radius} 0 "
        f"b {rectangle_width - radius + k:.2f} 0 "
        f"{rectangle_width} {radius - k:.2f} "
        f"{rectangle_width} {radius} "
        f"l {rectangle_width} {rectangle_height - radius} "
        f"b {rectangle_width} {rectangle_height - radius + k:.2f} "
        f"{rectangle_width - radius + k:.2f} {rectangle_height} "
        f"{rectangle_width - radius} {rectangle_height} "
        f"l {radius} {rectangle_height} "
        f"b {radius - k:.2f} {rectangle_height} "
        f"0 {rectangle_height - radius + k:.2f} "
        f"0 {rectangle_height - radius} "
        f"l 0 {radius} "
        f"b 0 {radius - k:.2f} "
        f"{radius - k:.2f} 0 "
        f"{radius} 0 c"
    )

    return (
        r"{\an7"
        + rf"\pos({left},{top})"
        + r"\bord0\shad0"
        + r"\1c&H000000&\1a&H00&"
        + r"\p1}"
        + drawing
        + r"{\p0}"
    )


def _make_multicolor_word_text(
    display_text: str,
    color: str,
    primary_color: str,
) -> str:
    ass_color = _ass_color(color)[4:]
    ass_primary = _ass_color(primary_color)[4:]

    return (
        rf"{{\1c&H{ass_color}&}}"
        + display_text
        + rf"{{\1c&H{ass_primary}&}}"
    )


def _make_caption_text(
    group: list[dict],
    uppercase: bool,
    use_karaoke: bool,
) -> str:
    pieces = []

    for word in group:
        text = word["text"]

        if uppercase:
            text = text.upper()

        text = _escape_ass_text(text)

        if use_karaoke:
            duration = max(
                1,
                round((word["end"] - word["start"]) * 100),
            )
            pieces.append(f"{{\\kf{duration}}}{text}")
        else:
            pieces.append(text)

    return " ".join(pieces)


def build_ass_file(
    output_path: str | Path,
    words: Sequence[Any],
    clip_start: float,
    clip_end: float,
    config: Mapping[str, Any] | None,
    width: int,
    height: int,
) -> Path:
    if clip_end <= clip_start:
        raise ValueError("clip_end must be greater than clip_start.")

    if width <= 0 or height <= 0:
        raise ValueError("Video dimensions must be positive.")

    if config is not None and not isinstance(config, Mapping):
        raise ValueError("Caption config must be a mapping.")

    supplied = dict(config) if config is not None else {}

    settings = dict(DEFAULT_CAPTION_CONFIG)
    settings.update(supplied)

    animation = str(settings.get("animation", "pop")).lower()

    if animation not in ("pop", "box", "fill", "none", "multicolor"):
        raise ValueError(f"Unsupported caption animation: {animation}")

    if animation == "pop":
        if "outline_color" not in supplied:
            settings["outline_color"] = "#000000"
        if "outline_width" not in supplied:
            settings["outline_width"] = 3
        if "primary_color" not in supplied:
            settings["primary_color"] = "#FFFFFF"

    elif animation == "box":
        settings["background_color"] = "#000000"
        settings["background_opacity"] = 100
        settings["primary_color"] = "#FFFFFF"
        settings["outline_color"] = "#000000"
        settings["shadow_enabled"] = False
        settings["shadow_strength"] = 0

    elif animation == "fill":
        if "highlight_color" not in supplied:
            settings["highlight_color"] = "#FFD54A"

    elif animation in ("none", "multicolor"):
        if "primary_color" not in supplied:
            settings["primary_color"] = "#FFFFFF"

    font = str(settings.get("font", "Poppins ExtraBold"))
    font = font.replace(",", "").replace("\n", "").strip() or "Arial"

    requested_size = max(
        12,
        min(200, int(_safe_number(settings.get("font_size"), 72))),
    )

    outline_width = max(
        0,
        min(20, int(_safe_number(settings.get("outline_width"), 4))),
    )

    shadow_enabled = bool(settings.get("shadow_enabled", True))
    shadow_strength = max(
        0,
        min(10, int(_safe_number(settings.get("shadow_strength"), 2))),
    )

    if not shadow_enabled:
        shadow_strength = 0

    words_per_group = max(
        1,
        min(12, int(_safe_number(settings.get("words_per_group"), 3))),
    )

    pop_scale = max(
        100,
        min(125, int(_safe_number(settings.get("pop_scale"), 112))),
    )

    primary = _ass_color(settings.get("primary_color", "#FFFFFF"))
    highlight = _ass_color(settings.get("highlight_color", "#FFFF00"))
    outline = _ass_color(settings.get("outline_color", "#000000"))

    background_enabled = bool(settings.get("background_enabled", False))

    opacity = max(
        0,
        min(100, _safe_number(settings.get("background_opacity", 88), 88)),
    )

    background_color = _ass_color(
        settings.get("background_color", "#241A38"),
        alpha=round(255 * (1 - opacity / 100)),
    )

    alignment, margin_v = _caption_position(
        settings.get("position", "bottom"), height
    )

    box_enabled = animation == "box"
    regular_background_enabled = False

    border_style = (
        3 if regular_background_enabled else 1
    )

    if box_enabled:
        outline_width = 0
        background_color = _ass_color("#000000", alpha=255)
        shadow_strength = 0
    elif regular_background_enabled:
        outline_width = max(outline_width, 2)

    normalized_words = _normalize_words(
        words, float(clip_start), float(clip_end)
    )

    margin_l = int(width * HORIZONTAL_SAFE_MARGIN)
    margin_r = int(width * HORIZONTAL_SAFE_MARGIN)
    available_width = max(1, width - margin_l - margin_r)

    box_padding = max(10, int(requested_size * 0.22))
    box_line_available_width = max(
        1,
        available_width - box_padding * 2,
    )

# // for changing font size
    pop_font_size = max(
        MIN_AUTO_FONT_SIZE,
        int(requested_size * 0.70),
    )
    pop_group_width = max(
        1,
        int(available_width * 100 / pop_scale),
    )

    if box_enabled:
        groups = _group_box_words(
            normalized_words,
            words_per_group,
            requested_size,
            box_line_available_width,
        )
    elif animation == "pop":
        groups = _group_pop_words(
            normalized_words,
            words_per_group,
            pop_font_size,
            pop_group_width,
            bool(settings.get("uppercase", True)),
        )
    else:
        groups = _group_words(normalized_words, words_per_group)

    fit_width = (
        int(available_width * 100 / pop_scale)
        if animation == "pop"
        else available_width
    )

    if animation == "fill":
        style_primary = highlight
        style_secondary = primary
    else:
        style_primary = primary
        style_secondary = primary

    header = [
        "[Script Info]",
        "Title: DaniClip Studio Captions",
        "ScriptType: v4.00+",
        f"PlayResX: {int(width)}",
        f"PlayResY: {int(height)}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        (
            "Format: Name, Fontname, Fontsize, PrimaryColour, "
            "SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, BorderStyle, Outline, Shadow, Alignment, "
            "MarginL, MarginR, MarginV, Encoding"
        ),
        (
            f"Style: Default,{font},{requested_size},"
            f"{style_primary},{style_secondary},{outline},{background_color},"
            f"1,0,{border_style},{outline_width},"
            f"{shadow_strength},{alignment},"
            f"{margin_l},{margin_r},{margin_v},1"
        ),
        "",
        "[Events]",
        (
            "Format: Layer, Start, End, Style, Name, MarginL, "
            "MarginR, MarginV, Effect, Text"
        ),
    ]

    dialogue_lines = []

    for group in groups:
        start = group[0]["start"]
        end = group[-1]["end"]

        if end <= start:
            continue

        uppercase = bool(settings.get("uppercase", True))
        words_text = _prepare_caption_text(group, uppercase)
        plain_text = " ".join(words_text)

        if animation == "box":
            # Every Box group is deliberately kept to ONE horizontal line.
            wrapped_lines = [list(range(len(words_text)))]

            # Only reduce font size when a single unusually long word
            # cannot fit in the available horizontal space.
            font_size = requested_size

            if len(words_text) == 1:
                font_size = _auto_fit_font_size(
                    words_text[0],
                    requested_size,
                    box_line_available_width,
                )

        elif animation == "pop":
            font_size = pop_font_size

            if len(words_text) == 1:
                font_size = _auto_fit_font_size(
                    words_text[0],
                    pop_font_size,
                    pop_group_width,
                )

            wrapped_lines = [list(range(len(words_text)))]

        else:
            font_size = _auto_fit_font_size(
                plain_text,
                requested_size,
                fit_width,
            )

            wrapped_lines = []
            current_line = []
            current_width = 0.0
            spacing_width = _estimate_text_width(" ", font_size)

            for word_index, word_text in enumerate(words_text):
                word_width = _estimate_text_width(word_text, font_size)

                candidate_width = (
                    word_width
                    if not current_line
                    else current_width + spacing_width + word_width
                )

                if current_line and candidate_width > available_width:
                    wrapped_lines.append(current_line)
                    current_line = []
                    current_width = 0.0

                current_line.append(word_index)

                if len(current_line) == 1:
                    current_width = word_width
                else:
                    current_width += spacing_width + word_width

            if current_line:
                wrapped_lines.append(current_line)

        use_karaoke = animation == "fill"
        caption_parts = []
        box_line_widths = []

        for line_index, line_word_indexes in enumerate(wrapped_lines):
            if line_index > 0:
                caption_parts.append(r"\N")

            line_width = 0.0

            for word_position, word_index in enumerate(line_word_indexes):
                if word_position > 0:
                    spacing = (
                        "  " if animation in ("pop", "box") else " "
                    )
                    caption_parts.append(spacing)
                    line_width += _estimate_text_width(
                        spacing, font_size
                    )

                word = group[word_index]
                word_text = words_text[word_index]

                line_width += _estimate_text_width(
                    word_text, font_size
                )

                if animation == "pop":
                    caption_parts.append(
                        _make_pop_word_text(
                            word,
                            word_text,
                            start,
                            pop_scale,
                            settings.get("primary_color", "#FFFFFF"),
                            settings.get("highlight_color", "#FF7A00"),
                        )
                    )

                elif animation == "box":
                    color = MULTICOLOR_PALETTE[
                        word_index % len(MULTICOLOR_PALETTE)
                    ]

                    caption_parts.append(
                        _make_box_word_text(
                            word,
                            word_text,
                            start,
                            color,
                            pop_scale,
                        )
                    )

                elif animation == "multicolor":
                    color = MULTICOLOR_PALETTE[
                        word_index % len(MULTICOLOR_PALETTE)
                    ]

                    caption_parts.append(
                        _make_multicolor_word_text(
                            word_text,
                            color,
                            settings.get("primary_color", "#FFFFFF"),
                        )
                    )

                elif use_karaoke:
                    duration = max(
                        1,
                        round(
                            (word["end"] - word["start"]) * 100
                        ),
                    )
                    caption_parts.append(
                        f"{{\\kf{duration}}}{word_text}"
                    )

                else:
                    caption_parts.append(word_text)

            box_line_widths.append(line_width)

        caption_text = "".join(caption_parts)

        if box_enabled:
            background_text = _make_box_background(
                box_line_widths,
                font_size,
                width,
                height,
                settings.get("position", "bottom"),
            )

            dialogue_lines.append(
                "Dialogue: 0,"
                f"{_ass_timestamp(start)},"
                f"{_ass_timestamp(end)},"
                "Default,,0,0,0,,"
                f"{background_text}"
            )

            _, box_top, _, box_height = _box_background_geometry(
                box_line_widths,
                font_size,
                width,
                height,
                settings.get("position", "bottom"),
            )

            center_y = box_top + box_height // 2

            caption_text = (
                rf"{{\an5\pos({width // 2},{center_y})\fs{font_size}}}"
                + caption_text
            )

            dialogue_layer = 1

        else:
            caption_text = f"{{\\fs{font_size}}}" + caption_text
            dialogue_layer = 0

        dialogue_lines.append(
            f"Dialogue: {dialogue_layer},"
            f"{_ass_timestamp(start)},"
            f"{_ass_timestamp(end)},"
            "Default,,0,0,0,,"
            f"{caption_text}"
        )

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        "\n".join(header + dialogue_lines) + "\n",
        encoding="utf-8-sig",
    )

    return destination
