#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
APP_TAG="$(python3 scripts/get_version.py --tag)"
APP_SEMVER="$(python3 scripts/get_version.py --semver)"

echo "=== EngFísica Brasil ${APP_TAG} (${APP_SEMVER}) — Build Offline Android (.apk) ==="
python3 scripts/configure_mobile_projects.py --sync-only

cd mobile
npm install --no-audit --no-fund
if [ ! -d android ]; then
  npx cap add android
fi
npx cap copy android
cd ..

python3 scripts/configure_mobile_projects.py

cd mobile/android
chmod +x gradlew
./gradlew assembleDebug --no-daemon

mkdir -p ../../dist
OUT_APK="../../dist/EngFisicaBrasil-${APP_TAG}-Android.apk"
cp app/build/outputs/apk/debug/app-debug.apk "${OUT_APK}"
echo "SUCESSO Android APK: ${OUT_APK}"
