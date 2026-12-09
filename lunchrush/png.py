"""Minimal PNG writer (stdlib only) for sample menu photos.

Generates small, real, valid PNG files — solid colour with a vertical
gradient — so the bucket stores genuine files that are retrieved whole,
not placeholder text.
"""

import struct
import zlib


def _chunk(chunk_type, data):
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def png_bytes(width, height, rgb_top, rgb_bottom):
    """Return PNG bytes for a width x height vertical gradient."""
    raw = bytearray()
    for y in range(height):
        t = y / max(height - 1, 1)
        r = round(rgb_top[0] + (rgb_bottom[0] - rgb_top[0]) * t)
        g = round(rgb_top[1] + (rgb_bottom[1] - rgb_top[1]) * t)
        b = round(rgb_top[2] + (rgb_bottom[2] - rgb_top[2]) * t)
        raw.append(0)  # filter: none
        raw.extend(bytes([r, g, b]) * width)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw)))
        + _chunk(b"IEND", b"")
    )


SAMPLE_PHOTOS = [
    # (key, width, height, top colour, bottom colour, description)
    ("photos/burger.png", 64, 48, (214, 158, 74), (146, 94, 38), "menu photo: lunch special burger"),
    ("photos/salad.png", 64, 48, (120, 200, 90), (46, 125, 50), "menu photo: garden salad"),
    ("photos/drink.png", 64, 48, (120, 180, 230), (40, 90, 180), "menu photo: iced drink"),
]
