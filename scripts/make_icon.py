#!/usr/bin/env python3
"""
Generates app icons for Windows (.ico), Android/PWA (192x192, 512x512 PNG),
and iOS (180x180 apple-touch-icon.png) using only Python stdlib.
"""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_ICO = ROOT / "assets" / "engfisica.ico"
ICONS_DIR = ROOT / "web" / "icons"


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


def render_png(size: int = 64, rounded: bool = True) -> bytes:
    cx = cy = (size - 1) / 2.0
    scale = size / 64.0
    pixels = []
    cos30 = math.cos(math.radians(30))
    sin30 = math.sin(math.radians(30))

    r_box = 14.5 * scale
    half_inner = (size / 2.0) - (15.0 * scale)
    rx_orbit = 21.0 * scale
    ry_orbit = 8.5 * scale
    orbit_thick = 1.8 * scale
    nuc_r = 5.8 * scale
    nuc_inner = 4.5 * scale

    for y in range(size):
        row = bytearray()
        row.append(0)  # filter type 0
        for x in range(size):
            if rounded:
                dx = abs(x - cx) - half_inner
                dy = abs(y - cy) - half_inner
                corner_dist = math.hypot(max(dx, 0.0), max(dy, 0.0))
                if corner_dist > r_box:
                    row.extend((0, 0, 0, 0))
                    continue
                alpha_edge = 255 if corner_dist <= (r_box - 1.2 * scale) else int(max(0.0, min(1.0, (r_box - corner_dist) / (1.2 * scale))) * 255)
            else:
                alpha_edge = 255

            t = (x + y) / (2.0 * size)
            px = (int(11 + 10 * t), int(16 + 14 * t), int(34 + 26 * t), alpha_edge)

            rx, ry = x - cx, y - cy
            # Orbit 1 (+30 deg)
            u1 = rx * cos30 + ry * sin30
            v1 = -rx * sin30 + ry * cos30
            d1 = abs(math.hypot(u1 / rx_orbit, v1 / ry_orbit) - 1.0) * (10.5 * scale)
            if d1 < orbit_thick:
                cov = int(max(0.0, min(1.0, (orbit_thick - d1) / (1.2 * scale))) * 240)
                px = _blend(px, (56, 189, 248, cov))

            # Orbit 2 (-30 deg)
            u2 = rx * cos30 - ry * sin30
            v2 = rx * sin30 + ry * cos30
            d2 = abs(math.hypot(u2 / rx_orbit, v2 / ry_orbit) - 1.0) * (10.5 * scale)
            if d2 < orbit_thick:
                cov = int(max(0.0, min(1.0, (orbit_thick - d2) / (1.2 * scale))) * 240)
                px = _blend(px, (129, 140, 248, cov))

            # Center nucleus
            dist_c = math.hypot(rx, ry)
            if dist_c < nuc_r:
                cov = 255 if dist_c < nuc_inner else int(max(0.0, (nuc_r - dist_c) / (1.3 * scale)) * 255)
                px = _blend(px, (56, 189, 248, cov))

            row.extend(px)
        pixels.append(bytes(row))

    raw = b"".join(pixels)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def build_all():
    OUT_ICO.parent.mkdir(parents=True, exist_ok=True)
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    ico_png = render_png(64, rounded=True)
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(ico_png), 6 + 16)
    OUT_ICO.write_bytes(header + entry + ico_png)

    (ICONS_DIR / "icon-192.png").write_bytes(render_png(192, rounded=True))
    (ICONS_DIR / "icon-512.png").write_bytes(render_png(512, rounded=True))
    # Opaque full-bleed background for iOS home screen icons
    (ICONS_DIR / "apple-touch-icon.png").write_bytes(render_png(180, rounded=False))

    print(f"Generated {OUT_ICO}, icon-192.png, icon-512.png, apple-touch-icon.png")


if __name__ == "__main__":
    build_all()
