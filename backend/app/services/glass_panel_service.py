
from pathlib import Path
import struct
import zlib
import math


def _hex_rgb(value):
    value = str(value).strip().lstrip("#")
    if len(value) != 6:
        raise ValueError("Color must be a six-digit hex value.")
    try:
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ValueError("Color must be a valid six-digit hex value.") from exc


def _png_chunk(kind, data):
    body = kind + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    )


def _write_rgba_png(path, width, height, pixel_row_factory):
    compressor = zlib.compressobj(level=6)
    compressed = bytearray()

    for y in range(height):
        row = pixel_row_factory(y)
        compressed.extend(compressor.compress(b"\x00" + row))

    compressed.extend(compressor.flush())

    header = struct.pack(
        ">IIBBBBB", width, height, 8, 6, 0, 0, 0
    )

    content = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", header)
        + _png_chunk(b"IDAT", bytes(compressed))
        + _png_chunk(b"IEND", b"")
    )

    Path(path).write_bytes(content)


def create_glass_panel_assets(
    width,
    height,
    output_dir,
    background_color="#181522",
    background_opacity=0.38,
    border_color="#8B5CF6",
    border_width=2,
    glow_color="#8B5CF6",
    corner_radius=34,
    glow_strength=0,
):
    # Allow compact caption-sized panels.
    width = max(120, int(width))
    height = max(64, int(height))

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    bg = _hex_rgb(background_color)
    border = _hex_rgb(border_color)
    glow = _hex_rgb(glow_color)

    fill_alpha = max(
        0, min(255, round(float(background_opacity) * 255))
    )
    border_width = max(0, min(12, int(border_width)))
    radius = max(
        8, min(int(corner_radius), width // 3, height // 3)
    )
    glow_strength = max(0, min(10, int(glow_strength)))

    def make_rows(is_mask):
        def build_row(y):
            row = bytearray(width * 4)

            for x in range(width):
                cx = min(max(x, radius), width - radius - 1)
                cy = min(max(y, radius), height - radius - 1)

                inside = (
                    (x - cx) ** 2 + (y - cy) ** 2
                    <= radius ** 2
                )

                offset = x * 4

                if is_mask:
                    if inside:
                        row[offset:offset + 4] = b"\xff\xff\xff\xff"
                    continue

                if not inside:
                    if glow_strength:
                        distance = math.sqrt(
                            (x - cx) ** 2 + (y - cy) ** 2
                        ) - radius

                        if distance >= 0:
                            alpha = int(
                                150
                                * (glow_strength / 10)
                                * math.exp(-((distance / 12) ** 2) / 2)
                            )
                            if alpha > 0:
                                row[offset:offset + 4] = bytes(
                                    (*glow, alpha)
                                )
                    continue

                inner_width = width - 2 * border_width
                inner_height = height - 2 * border_width
                inner_radius = max(1, radius - border_width)
                ix = x - border_width
                iy = y - border_width
                inner = False

                if inner_width > 0 and inner_height > 0:
                    icx = min(
                        max(ix, inner_radius),
                        inner_width - inner_radius - 1
                    )
                    icy = min(
                        max(iy, inner_radius),
                        inner_height - inner_radius - 1
                    )
                    inner = (
                        (ix - icx) ** 2 + (iy - icy) ** 2
                        <= inner_radius ** 2
                    )

                if not inner:
                    color = border
                    alpha = 205
                else:
                    color = bg
                    alpha = fill_alpha

                if glow_strength and alpha:
                    edge_distance = min(
                        x,
                        width - 1 - x,
                        y,
                        height - 1 - y
                    )
                    glow_alpha = int(
                        115
                        * (glow_strength / 10)
                        * math.exp(-((edge_distance / 10) ** 2) / 2)
                    )

                    if glow_alpha:
                        color = tuple(
                            round(
                                base * (1 - glow_alpha / 255)
                                + glow_channel * (glow_alpha / 255)
                            )
                            for base, glow_channel in zip(color, glow)
                        )

                row[offset:offset + 4] = bytes((*color, alpha))

            return row

        return build_row

    mask_path = output_dir / "glass_panel_mask.png"
    panel_path = output_dir / "glass_panel_overlay.png"

    _write_rgba_png(
        mask_path, width, height, make_rows(True)
    )
    _write_rgba_png(
        panel_path, width, height, make_rows(False)
    )

    return {
        "mask_path": mask_path,
        "panel_path": panel_path,
    }
