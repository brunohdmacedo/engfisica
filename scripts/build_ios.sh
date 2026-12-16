#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
APP_TAG="$(python3 scripts/get_version.py --tag)"
APP_SEMVER="$(python3 scripts/get_version.py --semver)"

echo "=== EngFísica Brasil ${APP_TAG} (${APP_SEMVER}) — Build Offline iOS (.ipa + Xcode) ==="
python3 scripts/configure_mobile_projects.py --sync-only

cd mobile
npm install --no-audit --no-fund
if [ ! -d ios ]; then
  npx cap add ios
fi
npx cap copy ios
cd ..

python3 scripts/configure_mobile_projects.py

mkdir -p dist
cd mobile/ios/App
if [ -f Podfile ] && command -v pod >/dev/null 2>&1; then
  pod install --repo-update || pod install
fi

# Package Xcode project for direct 1-click install via Mac + Xcode
cd ../..
zip -r -q "../dist/EngFisicaBrasil-${APP_TAG}-iOS-Xcode.zip" ios capacitor.config.json -x "ios/App/build/*"

# Build unsigned .ipa for AltStore / Sideloadly / TrollStore
cd ios/App
if [ -d App.xcworkspace ]; then
  xcodebuild -workspace App.xcworkspace -scheme App -configuration Release -sdk iphoneos \
    -derivedDataPath build CODE_SIGN_IDENTITY="" CODE_SIGNING_REQUIRED=NO CODE_SIGNING_ALLOWED=NO build
else
  xcodebuild -project App.xcodeproj -scheme App -configuration Release -sdk iphoneos \
    -derivedDataPath build CODE_SIGN_IDENTITY="" CODE_SIGNING_REQUIRED=NO CODE_SIGNING_ALLOWED=NO build
fi

rm -rf Payload
mkdir -p Payload
cp -R build/Build/Products/Release-iphoneos/App.app Payload/App.app
zip -r -q "../../../dist/EngFisicaBrasil-${APP_TAG}-iOS-unsigned.ipa" Payload
rm -rf Payload

echo "SUCESSO iOS IPA: dist/EngFisicaBrasil-${APP_TAG}-iOS-unsigned.ipa"
echo "SUCESSO iOS Xcode: dist/EngFisicaBrasil-${APP_TAG}-iOS-Xcode.zip"
