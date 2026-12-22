#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== EngFísica Brasil — Build Offline macOS (.app / .dmg) ==="
python3 --version

python3 -m pip install --upgrade pip pyinstaller pillow
python3 -m unittest discover -s tests -v
[ -f assets/engfisica.icns ] || python3 scripts/make_icon.py   # os ícones já estão no repositório
python3 -m PyInstaller --clean --noconfirm engfisica.spec

dist/EngFisicaBrasil.app/Contents/MacOS/EngFisicaBrasil --check
codesign --force --deep --sign - dist/EngFisicaBrasil.app
codesign --verify --deep --strict dist/EngFisicaBrasil.app

rm -f dist/EngFisicaBrasil-macOS.dmg
rm -rf dmg-root && mkdir dmg-root
cp -R dist/EngFisicaBrasil.app dmg-root/
ln -s /Applications dmg-root/Applications
cp packaging-macos-LEIA-ME.txt dmg-root/LEIA-ME.txt
hdiutil create -volname "EngFisica Brasil" -srcfolder dmg-root -ov -format UDZO dist/EngFisicaBrasil-macOS.dmg
rm -rf dmg-root

echo ""
echo "SUCESSO!"
echo "  App: dist/EngFisicaBrasil.app"
echo "  DMG: dist/EngFisicaBrasil-macOS.dmg"
