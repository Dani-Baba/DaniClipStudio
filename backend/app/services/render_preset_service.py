
"""
DaniClip Studio - Render Preset Configuration

Central configuration and validation for caption styles, hooks,
video layouts, camera styling, and built-in visual presets.

This module is intentionally independent of FFmpeg and external AI.
All processing and configuration remain local.
"""

from copy import deepcopy
import re


CONFIG_VERSION = 1

# ---------------------------------------------------------------------
# Supported options
# ---------------------------------------------------------------------

CAPTION_ANIMATIONS = ("pop", "box")

LAYOUTS = (
    "blur_background",
    "zoom",
    "crop",
    "left",
    "right",
    "fit",
    "split",
    "gameplay",
    "podcast",
)

CAPTION_POSITIONS = ("top", "center", "bottom")

FONT_NAMES = (
    "Poppins ExtraBold",
    "Poppins Black",
    "Anton",
    "Archivo Black",
    "Bebas Neue",
    "Bangers",
    "Luckiest Guy",
    "Lilita One",
    "Titan One",
    "Permanent Marker",
    "Righteous",
    "Noto Nastaliq Urdu",
    "Noto Sans Devanagari",
)

# ---------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------

DEFAULT_CAPTION = {
    "enabled": True,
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
    "background_preset": "solid_black",
    "background_color": "#000000",
    "background_opacity": 100,
    "border_enabled": False,
    "border_color": "#7C3AED",
    "border_width": 2,
    "corner_radius": 24,
    "glow_enabled": False,
    "glow_color": "#7C3AED",
    "glow_strength": 2,
}

DEFAULT_HOOK = {
    "enabled": True,
    "text": "",
    "font": "Poppins ExtraBold",
    "font_size": 64,
    "color": "#FFFFFF",
    "background_enabled": True,
    "background_color": "#FFFFFF",
    "background_opacity": 100,
    "outline_width": 2,
    "outline_color": "#000000",
    "position": "top",
    "uppercase": False,
}

DEFAULT_CAMERA = {
    "enabled": False,
    "corner_radius": 12,
    "border_width": 3,
    "border_color": "#FFFFFF",
    "box": None,
}

DEFAULT_RENDER_CONFIG = {
    "version": CONFIG_VERSION,
    "template_id": "daniclip_default",
    "layout": "blur_background",
    "captions": deepcopy(DEFAULT_CAPTION),
    "hook": deepcopy(DEFAULT_HOOK),
    "camera": deepcopy(DEFAULT_CAMERA),
    "source_crop": None,
    "game_crop": None,
}


# ---------------------------------------------------------------------
# Built-in templates
# ---------------------------------------------------------------------

def _make_template(template_id, name, description, config):
    return {
        "id": template_id,
        "name": name,
        "description": description,
        "builtin": True,
        "config": deepcopy(config),
    }


def _template_config(
    caption=None,
    layout="blur_background",
    hook=None,
    camera=None,
):
    config = deepcopy(DEFAULT_RENDER_CONFIG)

    if caption:
        config["captions"].update(deepcopy(caption))

    if hook:
        config["hook"].update(deepcopy(hook))

    if camera:
        config["camera"].update(deepcopy(camera))

    config["layout"] = layout
    return config


BUILTIN_TEMPLATES = (
    _make_template(
        "daniclip_default",
        "DaniClip Default",
        "Clean captions with blurred background.",
        _template_config(),
    ),
    _make_template(
        "bounce",
        "Bounce",
        "Animated pop captions with strong emphasis.",
        _template_config({
            "animation": "pop",
            "font": "Poppins ExtraBold",
            "highlight_color": "#FFF000",
            "words_per_group": 3,
            "pop_scale": 115,
        }),
    ),
    _make_template(
        "hype",
        "Hype",
        "Bold, high-contrast animated captions.",
        _template_config({
            "animation": "pop",
            "font": "Anton",
            "font_size": 82,
            "primary_color": "#FFFFFF",
            "highlight_color": "#FF3B30",
            "outline_width": 6,
            "words_per_group": 2,
            "uppercase": True,
        }),
    ),
    _make_template(
        "clean",
        "Clean",
        "Clean, readable Pop captions.",
        _template_config({
            "animation": "pop",
            "font": "Poppins ExtraBold",
            "font_size": 60,
            "outline_width": 2,
            "shadow_enabled": False,
            "words_per_group": 4,
            "uppercase": False,
        }),
    ),
    _make_template(
        "box",
        "Box",
        "Captions displayed with a background box.",
        _template_config({
            "animation": "box",
            "background_enabled": True,
            "background_preset": "solid_black",
            "background_color": "#000000",
            "background_opacity": 100,
        }),
    ),
    _make_template(
        "fill",
        "Pop Focus",
        "Pop captions with bold color emphasis.",
        _template_config({
            "animation": "pop",
            "primary_color": "#FFFFFF",
            "highlight_color": "#00E5FF",
            "words_per_group": 3,
        }),
    ),
    _make_template(
        "one_word",
        "One Word",
        "Emphasizes one spoken word at a time.",
        _template_config({
            "animation": "pop",
            "words_per_group": 1,
            "font_size": 88,
            "uppercase": True,
        }),
    ),
    _make_template(
        "minimal",
        "Minimal",
        "Small, understated captions.",
        _template_config({
            "animation": "pop",
            "font_size": 48,
            "outline_width": 1,
            "shadow_enabled": False,
            "words_per_group": 5,
            "uppercase": False,
        }),
    ),
    _make_template(
        "full_screen",
        "Full Screen",
        "Source video fills the output frame.",
        _template_config(layout="crop"),
    ),
    _make_template(
        "podcast_split",
        "Podcast Split",
        "Two-person vertical composition.",
        _template_config(layout="podcast"),
    ),
    _make_template(
        "cam_on_top",
        "Camera on Top",
        "Camera stacked above the main video.",
        _template_config(
            layout="gameplay",
            camera={
                "enabled": True,
                "corner_radius": 8,
                "border_width": 2,
                "border_color": "#FFFFFF",
                "box": {
                    "x": 0,
                    "y": 0,
                    "w": 100,
                    "h": 40,
                },
            },
        ),
    ),
)


# ---------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------

_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _require_mapping(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object.")
    return value


def _validate_color(value, field):
    if not isinstance(value, str) or not _COLOR_PATTERN.fullmatch(value):
        raise ValueError(
            f"{field} must be a six-digit hexadecimal color, e.g. #FFFFFF."
        )
    return value.upper()


def _validate_bool(value, field):
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be true or false.")
    return value


def _validate_number(value, field, minimum, maximum, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number.")

    if integer and not isinstance(value, int):
        raise ValueError(f"{field} must be an integer.")

    if value < minimum or value > maximum:
        raise ValueError(
            f"{field} must be between {minimum} and {maximum}."
        )

    return value


def _validate_choice(value, field, allowed):
    if value not in allowed:
        raise ValueError(
            f"Unsupported {field}: {value!r}. "
            f"Allowed values: {', '.join(allowed)}"
        )
    return value


def _validate_optional_box(value, field):
    if value is None:
        return None

    box = _require_mapping(value, field)
    required = ("x", "y", "w", "h")

    if any(key not in box for key in required):
        raise ValueError(f"{field} requires x, y, w and h.")

    result = {
        key: _validate_number(
            box[key],
            f"{field}.{key}",
            0,
            100,
        )
        for key in required
    }

    if result["w"] <= 0 or result["h"] <= 0:
        raise ValueError(f"{field} width and height must be positive.")

    if result["x"] + result["w"] > 100:
        raise ValueError(f"{field} exceeds the right frame boundary.")

    if result["y"] + result["h"] > 100:
        raise ValueError(f"{field} exceeds the bottom frame boundary.")

    return result


# ---------------------------------------------------------------------
# Caption validation
# ---------------------------------------------------------------------

def clean_caption_config(raw=None):
    raw = _require_mapping(raw or {}, "captions")
    result = deepcopy(DEFAULT_CAPTION)

    for key in raw:
        if key not in result:
            raise ValueError(f"Unknown caption setting: {key}")

    result.update(raw)

    # Backward compatibility: older projects may still contain removed styles.
    # Convert those legacy values to Pop so existing projects keep rendering.
    legacy_animation = result.get("animation")
    if isinstance(legacy_animation, str) and legacy_animation.lower() in {
        "fill",
        "none",
        "multicolor",
    }:
        result["animation"] = "pop"

    result["enabled"] = _validate_bool(
        result["enabled"], "captions.enabled"
    )
    result["animation"] = _validate_choice(
        result["animation"], "caption animation", CAPTION_ANIMATIONS
    )
    result["font"] = _validate_choice(
        result["font"], "caption font", FONT_NAMES
    )
    result["font_size"] = _validate_number(
        result["font_size"], "captions.font_size", 24, 160, True
    )

    for key in (
        "primary_color",
        "highlight_color",
        "key_color",
        "outline_color",
        "background_color",
    ):
        result[key] = _validate_color(
            result[key], f"captions.{key}"
        )

    result["outline_width"] = _validate_number(
        result["outline_width"], "captions.outline_width", 0, 14, True
    )
    result["shadow_enabled"] = _validate_bool(
        result["shadow_enabled"], "captions.shadow_enabled"
    )
    result["shadow_strength"] = _validate_number(
        result["shadow_strength"], "captions.shadow_strength", 0, 10, True
    )
    result["words_per_group"] = _validate_number(
        result["words_per_group"], "captions.words_per_group", 1, 5, True
    )
    result["uppercase"] = _validate_bool(
        result["uppercase"], "captions.uppercase"
    )
    result["pop_scale"] = _validate_number(
        result["pop_scale"], "captions.pop_scale", 100, 120, True
    )
    result["position"] = _validate_choice(
        result["position"], "caption position", CAPTION_POSITIONS
    )
    result["background_enabled"] = _validate_bool(
        result["background_enabled"], "captions.background_enabled"
    )
    result["background_preset"] = _validate_choice(
        result["background_preset"], "Box background preset",
        ("solid_black", "dark_glass", "purple_glass", "midnight_blue", "custom"),
    )
    for key in ("border_enabled", "glow_enabled"):
        result[key] = _validate_bool(result[key], f"captions.{key}")
    for key in ("border_color", "glow_color"):
        result[key] = _validate_color(result[key], f"captions.{key}")
    result["border_width"] = _validate_number(
        result["border_width"], "captions.border_width", 0, 12, True
    )
    result["corner_radius"] = _validate_number(
        result["corner_radius"], "captions.corner_radius", 0, 100, True
    )
    result["glow_strength"] = _validate_number(
        result["glow_strength"], "captions.glow_strength", 0, 10, True
    )
    result["background_opacity"] = _validate_number(
        result["background_opacity"],
        "captions.background_opacity",
        0,
        100,
        True,
    )

    return result


# ---------------------------------------------------------------------
# Hook / Big Text validation
# ---------------------------------------------------------------------

def clean_hook_config(raw=None):
    raw = _require_mapping(raw or {}, "hook")
    result = deepcopy(DEFAULT_HOOK)

    for key in raw:
        if key not in result:
            raise ValueError(f"Unknown hook setting: {key}")

    result.update(raw)

    result["enabled"] = _validate_bool(
        result["enabled"], "hook.enabled"
    )

    text = result["text"]

    if not isinstance(text, str):
        raise ValueError("hook.text must be text.")

    text = text.replace("\x00", " ")
    text = re.sub(r"[\r\n\t]+", " ", text)
    result["text"] = re.sub(r"\s+", " ", text).strip()[:60]

    result["font"] = _validate_choice(
        result["font"], "hook font", FONT_NAMES
    )
    result["font_size"] = _validate_number(
        result["font_size"], "hook.font_size", 24, 160, True
    )
    result["color"] = _validate_color(
        result["color"], "hook.color"
    )
    result["background_enabled"] = _validate_bool(
        result["background_enabled"], "hook.background_enabled"
    )
    result["background_color"] = _validate_color(
        result["background_color"], "hook.background_color"
    )
    result["background_opacity"] = _validate_number(
        result["background_opacity"],
        "hook.background_opacity",
        0,
        100,
        True,
    )
    result["outline_width"] = _validate_number(
        result["outline_width"], "hook.outline_width", 0, 14, True
    )
    result["outline_color"] = _validate_color(
        result["outline_color"], "hook.outline_color"
    )
    result["position"] = _validate_choice(
        result["position"], "hook position", CAPTION_POSITIONS
    )
    result["uppercase"] = _validate_bool(
        result["uppercase"], "hook.uppercase"
    )

    return result


# ---------------------------------------------------------------------
# Camera and complete render configuration
# ---------------------------------------------------------------------

def clean_camera_config(raw=None):
    raw = _require_mapping(raw or {}, "camera")
    result = deepcopy(DEFAULT_CAMERA)

    for key in raw:
        if key not in result:
            raise ValueError(f"Unknown camera setting: {key}")

    result.update(raw)

    result["enabled"] = _validate_bool(
        result["enabled"], "camera.enabled"
    )
    result["corner_radius"] = _validate_number(
        result["corner_radius"], "camera.corner_radius", 0, 50, True
    )
    result["border_width"] = _validate_number(
        result["border_width"], "camera.border_width", 0, 24, True
    )
    result["border_color"] = _validate_color(
        result["border_color"], "camera.border_color"
    )
    result["box"] = _validate_optional_box(
        result["box"], "camera.box"
    )

    return result


def clean_render_config(raw=None):
    raw = _require_mapping(raw or {}, "render config")

    # Backward compatibility:
    # Older projects may include template_name as display metadata.
    # It is not part of the actual render configuration.
    raw = {
        key: value
        for key, value in raw.items()
        if key != "template_name"
    }

    allowed = set(DEFAULT_RENDER_CONFIG)

    for key in raw:
        if key not in allowed:
            raise ValueError(f"Unknown render configuration field: {key}")

    result = deepcopy(DEFAULT_RENDER_CONFIG)
    result.update(raw)

    if result["version"] != CONFIG_VERSION:
        raise ValueError("Unsupported render configuration version.")

    if not isinstance(result["template_id"], str) or not result["template_id"]:
        raise ValueError("template_id must be a non-empty string.")

    result["layout"] = _validate_choice(
        result["layout"], "layout", LAYOUTS
    )
    result["captions"] = clean_caption_config(result["captions"])
    result["hook"] = clean_hook_config(result["hook"])
    result["camera"] = clean_camera_config(result["camera"])

    result["source_crop"] = _validate_optional_box(
        result["source_crop"], "source_crop"
    )
    result["game_crop"] = _validate_optional_box(
        result["game_crop"], "game_crop"
    )

    return result


# ---------------------------------------------------------------------
# Template catalog helpers
# ---------------------------------------------------------------------

def list_builtin_templates():
    """Return independent copies of all built-in templates."""
    return deepcopy(list(BUILTIN_TEMPLATES))


def get_builtin_template(template_id):
    """Return a built-in template by its stable ID."""
    for template in BUILTIN_TEMPLATES:
        if template["id"] == template_id:
            return deepcopy(template)

    return None


def resolve_builtin_template(template_id=None):
    """Resolve and validate a built-in template configuration."""
    selected_id = template_id or "daniclip_default"
    template = get_builtin_template(selected_id)

    if template is None:
        raise ValueError(f"Unknown built-in template: {selected_id}")

    return clean_render_config(template["config"])


def get_layout_catalog():
    """Return stable layout IDs and user-facing descriptions."""
    return [
        {
            "id": "blur_background",
            "name": "Blur Background",
            "description": "Blurred background with fitted foreground video.",
        },
        {
            "id": "zoom",
            "name": "Zoom",
            "description": "Zoomed crop of the source video.",
        },
        {
            "id": "crop",
            "name": "Full Screen Crop",
            "description": "Fill the output frame by cropping the source.",
        },
        {
            "id": "left",
            "name": "Left Focus",
            "description": "Crop while keeping the left side visible.",
        },
        {
            "id": "right",
            "name": "Right Focus",
            "description": "Crop while keeping the right side visible.",
        },
        {
            "id": "fit",
            "name": "Fit",
            "description": "Show the full source with padding if required.",
        },
        {
            "id": "split",
            "name": "Split Screen",
            "description": "Show two source regions in a vertical composition.",
        },
        {
            "id": "gameplay",
            "name": "Gameplay + Camera",
            "description": "Gameplay with a separately detected camera overlay.",
        },
        {
            "id": "podcast",
            "name": "Podcast Split",
            "description": "Speaker-aware split composition.",
        },
    ]
