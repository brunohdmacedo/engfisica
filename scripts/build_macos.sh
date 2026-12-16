#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== EngFísica Brasil — Build Offline macOS (.app / .dmg) ==="
python3 --version

python3 -m pip install --upgrade pip pyinstaller pillow
python3 -m unittest discover -s tests -v
python3 scripts/make_icon.py
python3 -m PyInstaller --clean --noconfirm engfisica.spec

dist/EngFisicaBrasil.app/Contents/MacOS/EngFisicaBrasil --check

rm -f dist/EngFisicaBrasil-macOS.dmg
hdiutil create -volname "EngFisica Brasil" -srcfolder dist/EngFisicaBrasil.app -ov -format UDZO dist/EngFisicaBrasil-macOS.dmg

echo ""
echo "SUCESSO!"
echo "  App: dist/EngFisicaBrasil.app"
echo "  DMG: dist/EngFisicaBrasil-macOS.dmg"
