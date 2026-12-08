"""Generate assets/app.ico (and app.png) with the standard library only.

The mark: a 2x2 grid of rounded tiles on a rounded square, the top-right tile in
the accent color (DESIGN.md --accent). Run: py -3 -I tools/make_icon.py
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

BG = (28, 30, 34)        # --panel (dark)
TILE = (223, 226, 230)   # --neutral-btn (dark)
ACCENT = (75, 141, 248)  # --accent (dark)


def rounded_rect_alpha(x: float, y: float, x0: float, y0: float, x1: float, y1: float, r: float) -> float:
    """Coverage (0..1) of pixel center (x, y) in a rounded rectangle, with 1px antialiasing."""
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 - r
    return max(0.0, min(1.0, 0.5 - d))


def render(size: int) -> bytes:
    s = size / 256
    pad = 8 * s
    bg = (pad, pad, size - pad, size - pad, 56 * s)
    gap, inset = 18 * s, 48 * s
    tile = (size - 2 * inset - gap) / 2
    tiles = []
    for row in range(2):
        for col in range(2):
            x0 = inset + col * (tile + gap)
            y0 = inset + row * (tile + gap)
            color = ACCENT if (row, col) == (0, 1) else TILE
            tiles.append(((x0, y0, x0 + tile, y0 + tile, 16 * s), color))
    rows = []
    for py in range(size):
        line = bytearray([0])  # PNG filter: none
        for px in range(size):
            x, y = px + 0.5, py + 0.5
            a = rounded_rect_alpha(x, y, *bg)
            r, g, b = BG
            for rect, color in tiles:
                ta = rounded_rect_alpha(x, y, *rect)
                if ta:
                    r = round(r + (color[0] - r) * ta)
                    g = round(g + (color[1] - g) * ta)
                    b = round(b + (color[2] - b) * ta)
            line += bytes((r, g, b, round(a * 255)))
        rows.append(bytes(line))
    return png(size, b"".join(rows))


def png(size: int, raw: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def ico(images: list[tuple[int, bytes]]) -> bytes:
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    return header + entries + blobs


def main() -> None:
    OUT.mkdir(exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = [(n, render(n)) for n in sizes]
    (OUT / "app.ico").write_bytes(ico(images))
    (OUT / "app.png").write_bytes(images[-1][1])
    (ROOT / "static" / "favicon.png").write_bytes(dict(images)[64])
    print("wrote", OUT / "app.ico", OUT / "app.png", ROOT / "static" / "favicon.png")


if __name__ == "__main__":
    main()
