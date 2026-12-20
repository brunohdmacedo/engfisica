#!/usr/bin/env python3
"""Gera os ícones do app (Windows .ico, macOS .icns, PWA 192/512 e iOS 180) a partir de web/icons/icon.svg,
a mesma logo (átomo) do cabeçalho do site. Precisa de: pip install playwright pillow (e um Chrome: CHROMIUM=caminho, se preciso).
    python3 scripts/make_icon.py"""
import base64
import os
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SVG = (ROOT / "web" / "icons" / "icon.svg").read_text(encoding="utf-8")
ICONS = ROOT / "web" / "icons"
URI = "data:image/svg+xml;base64," + base64.b64encode(SVG.encode()).decode()
# iOS pede imagem sem cantos transparentes: o mesmo desenho, sangrando até a borda
CHEIO = SVG.replace('<rect x="1" y="1" width="62" height="62" rx="14"', '<rect width="64" height="64"')
URI_CHEIO = "data:image/svg+xml;base64," + base64.b64encode(CHEIO.encode()).decode()


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
        pg = b.new_page()

        def png(uri, t, saida, fundo=False):
            pg.set_viewport_size({"width": t, "height": t})
            pg.set_content(f'<body style="margin:0;background:transparent"><img src="{uri}" width="{t}" height="{t}" style="display:block">')
            pg.wait_for_timeout(100)
            pg.screenshot(path=str(saida), omit_background=not fundo)

        png(URI, 192, ICONS / "icon-192.png")
        png(URI, 512, ICONS / "icon-512.png")
        png(URI_CHEIO, 180, ICONS / "apple-touch-icon.png", fundo=True)
        png(URI, 1024, ROOT / "assets" / "engfisica-1024.png")
        b.close()
    grande = Image.open(ROOT / "assets" / "engfisica-1024.png")
    grande.save(ROOT / "assets" / "engfisica.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    grande.save(ROOT / "assets" / "engfisica.icns")
    (ROOT / "assets" / "engfisica-1024.png").unlink()
    print("ícones gerados")


if __name__ == "__main__":
    main()
