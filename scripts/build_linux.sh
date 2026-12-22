#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

APP_TAG="$(python3 scripts/get_version.py --tag)"
APP_SEMVER="$(python3 scripts/get_version.py --semver)"

echo "=== EngFísica Brasil ${APP_TAG} (${APP_SEMVER}) — Build Offline Linux (ELF, .tar.gz e .deb) ==="
python3 --version

python3 -m pip install --upgrade pip pyinstaller
python3 -m unittest discover -s tests -v
# Os ícones já estão no repositório; só gera de novo se faltarem (exige Pillow e Playwright).
[ -f web/icons/icon-512.png ] || { python3 -m pip install pillow playwright && python3 scripts/make_icon.py; }
python3 -m PyInstaller --clean --noconfirm engfisica.spec

dist/EngFisicaBrasil --check

rm -rf release-linux dist/EngFisicaBrasil-Linux-x64.tar.gz dist/EngFisicaBrasil-Linux-x64.deb
mkdir -p release-linux
cp dist/EngFisicaBrasil release-linux/
cp web/icons/icon-512.png release-linux/engfisica-brasil.png
cp .env.example release-linux/.env.example

cat > release-linux/engfisica-brasil.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=EngFísica Brasil
Comment=Grade, Pré-requisitos, Pomodoro e Agenda de Engenharia Física (Offline)
Exec=/usr/local/bin/EngFisicaBrasil
Icon=engfisica-brasil
Terminal=false
Categories=Education;Science;
EOF

cat > release-linux/LEIA-ME.txt <<'EOF'
EngFisica Brasil - Versao Linux Offline (x64)
=============================================
1. Execute ./EngFisicaBrasil (funciona 100% sem internet).
2. Dados salvos localmente em ~/.engfisica-brasil/engfisica.db.
3. Conta Demo: demo@engfisica.br / engfisica2026
4. Creditos: (c) 2026 Capivatech por Bruno H. D. Macedo (AGPL-3.0).
EOF

tar -czf dist/EngFisicaBrasil-Linux-x64.tar.gz -C release-linux .

if command -v dpkg-deb >/dev/null 2>&1; then
  rm -rf deb-pkg
  mkdir -p deb-pkg/DEBIAN deb-pkg/usr/local/bin deb-pkg/usr/share/applications deb-pkg/usr/share/icons/hicolor/512x512/apps
  cp dist/EngFisicaBrasil deb-pkg/usr/local/bin/EngFisicaBrasil
  chmod 0755 deb-pkg/usr/local/bin/EngFisicaBrasil
  cp release-linux/engfisica-brasil.desktop deb-pkg/usr/share/applications/engfisica-brasil.desktop
  cp web/icons/icon-512.png deb-pkg/usr/share/icons/hicolor/512x512/apps/engfisica-brasil.png
  cat > deb-pkg/DEBIAN/control <<EOF
Package: engfisica-brasil
Version: ${APP_SEMVER}
Section: education
Priority: optional
Architecture: amd64
Maintainer: Bruno H. D. Macedo <brunohdmacedo@gmail.com>
Description: Plataforma offline de Engenharia Fisica do Brasil com Pomodoro e diagrama de pre-requisitos.
EOF
  dpkg-deb --build deb-pkg dist/EngFisicaBrasil-Linux-x64.deb
  rm -rf deb-pkg
fi

echo ""
echo "SUCESSO!"
echo "  Binário: dist/EngFisicaBrasil"
echo "  Pacote:  dist/EngFisicaBrasil-Linux-x64.tar.gz"
[ -f dist/EngFisicaBrasil-Linux-x64.deb ] && echo "  Debian:  dist/EngFisicaBrasil-Linux-x64.deb"
