#!/usr/bin/env python3
"""
Generates a 64x64 RGBA PNG-in-ICO icon at assets/engfisica.ico using only Python stdlib.
"""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_ICO = ROOT / "assets" / "engfisica.ico"


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _blend(dst, src):
    sr, sg, sb, sa = src
    if sa <= 0:
        return dst
    if sa >= 255:
        return src
    dr, dg, db, da = dst
    a = sa / 255.0
    inv = 1.0 - a
    return (
        int(sr * a + dr * inv),
        int(sg * a + dg * inv),
        int(sb * a + db * inv),
        min(255, int(sa + da * inv)),
    )


def render_png(size: int = 64) -> bytes:
    cx = cy = (size - 1) / 2.0
    pixels = []
    cos30 = math.cos(math.radians(30))
    sin30 = math.sin(math.radians(30))

    for y in range(size):
        row = bytearray()
        row.append(0)  # filter type 0
        for x in range(size):
            # Rounded square mask (radius ~14)
            dx = abs(x - cx) - (size / 2.0 - 15.0)
            dy = abs(y - cy) - (size / 2.0 - 15.0)
            corner_dist = math.hypot(max(dx, 0.0), max(dy, 0.0))
            if corner_dist > 14.5:
                px = (0, 0, 0, 0)
            else:
                alpha_edge = 255 if corner_dist <= 13.3 else int(max(0.0, min(1.0, 14.5 - corner_dist)) * 255)
                # Subtle navy-indigo gradient background
                t = (x + y) / (2.0 * size)
                bg = (int(11 + 10 * t), int(16 + 14 * t), int(34 + 26 * t), alpha_edge)
                px = bg

                rx, ry = x - cx, y - cy
                # Orbit 1 (+30 deg)
                u1 = rx * cos30 + ry * sin30
                v1 = -rx * sin30 + ry * cos30
                d1 = abs(math.hypot(u1 / 21.0, v1 / 8.5) - 1.0) * 10.5
                if d1 < 1.8:
                    cov = int(max(0.0, min(1.0, (1.8 - d1) / 1.2)) * 240)
                    px = _blend(px, (56, 189, 248, cov))

                # Orbit 2 (-30 deg)
                u2 = rx * cos30 - ry * sin30
                v2 = rx * sin30 + ry * cos30
                d2 = abs(math.hypot(u2 / 21.0, v2 / 8.5) - 1.0) * 10.5
                if d2 < 1.8:
                    cov = int(max(0.0, min(1.0, (1.8 - d2) / 1.2)) * 240)
                    px = _blend(px, (129, 140, 248, cov))

                # Center nucleus
                dist_c = math.hypot(rx, ry)
                if dist_c < 5.8:
                    cov = 255 if dist_c < 4.5 else int(max(0.0, (5.8 - dist_c) / 1.3) * 255)
                    px = _blend(px, (56, 189, 248, cov))

            row.extend(px)
        pixels.append(bytes(row))

    raw = b"".join(pixels)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def build_ico(out_path: Path):
    png_bytes = render_png(64)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # ICONDIR (6 bytes) + ICONDIRENTRY (16 bytes) + PNG payload
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(png_bytes), 6 + 16)
    out_path.write_bytes(header + entry + png_bytes)
    print(f"Generated {out_path} ({len(png_bytes) + 22} bytes)")


if __name__ == "__main__":
    build_ico(OUT_ICO)
