#!/usr/bin/env python3
"""
Prepares mobile/www (100% offline copy of web/) and injects the exact Datalog
version (from web/data/changelog.json) plus native launcher icons into the
generated Capacitor Android and iOS projects.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import get_version  # noqa: E402

WEB_DIR = ROOT / "web"
MOBILE_DIR = ROOT / "mobile"
WWW_DIR = MOBILE_DIR / "www"
ICON_SRC = WEB_DIR / "icons" / "icon-512.png"


def sync_web_to_www():
    if WWW_DIR.exists():
        shutil.rmtree(WWW_DIR)
    shutil.copytree(WEB_DIR, WWW_DIR)
    print(f"Synced {WEB_DIR} -> {WWW_DIR}")


def configure_android(semver: str, code: int):
    android_dir = MOBILE_DIR / "android"
    if not android_dir.exists():
        return

    gradle_file = android_dir / "app" / "build.gradle"
    if gradle_file.exists():
        txt = gradle_file.read_text(encoding="utf-8")
        txt = re.sub(r"versionCode\s+\d+", f"versionCode {code}", txt, count=1)
        txt = re.sub(r'versionName\s+"[^"]+"', f'versionName "{semver}"', txt, count=1)
        gradle_file.write_text(txt, encoding="utf-8")
        print(f"Updated Android build.gradle -> versionName={semver}, versionCode={code}")

    # Replace mipmap launcher icons using Pillow when available
    try:
        from PIL import Image
        src = Image.open(ICON_SRC).convert("RGBA")
        sizes = {
            "mipmap-mdpi": 48,
            "mipmap-hdpi": 72,
            "mipmap-xhdpi": 96,
            "mipmap-xxhdpi": 144,
            "mipmap-xxxhdpi": 192,
        }
        res_dir = android_dir / "app" / "src" / "main" / "res"
        for folder, px in sizes.items():
            target_dir = res_dir / folder
            if not target_dir.exists():
                continue
            resized = src.resize((px, px), Image.Resampling.LANCZOS)
            for fname in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
                out = target_dir / fname
                if out.exists():
                    resized.save(out, format="PNG")
        print("Applied Android launcher icons from web/icons/icon-512.png")
    except Exception as exc:
        print(f"Warning: could not update Android icons ({exc})")


def configure_ios(semver: str, code: int):
    ios_dir = MOBILE_DIR / "ios" / "App"
    if not ios_dir.exists():
        return

    pbx = ios_dir / "App.xcodeproj" / "project.pbxproj"
    if pbx.exists():
        txt = pbx.read_text(encoding="utf-8")
        txt = re.sub(r"MARKETING_VERSION = [^;]+;", f"MARKETING_VERSION = {semver};", txt)
        txt = re.sub(r"CURRENT_PROJECT_VERSION = [^;]+;", f"CURRENT_PROJECT_VERSION = {code};", txt)
        pbx.write_text(txt, encoding="utf-8")
        print(f"Updated iOS project.pbxproj -> MARKETING_VERSION={semver}, CURRENT_PROJECT_VERSION={code}")

    plist = ios_dir / "App" / "Info.plist"
    if plist.exists():
        txt = plist.read_text(encoding="utf-8")
        txt = re.sub(
            r"(<key>CFBundleDisplayName</key>\s*<string>)[^<]*(</string>)",
            r"\1EngFísica Brasil\2",
            txt,
        )
        plist.write_text(txt, encoding="utf-8")

    # Apple requires opaque 1024x1024 RGB PNG without alpha for AppIcon
    try:
        from PIL import Image
        iconset = ios_dir / "App" / "Assets.xcassets" / "AppIcon.appiconset"
        if iconset.exists():
            src = Image.open(ICON_SRC).convert("RGBA")
            bg = Image.new("RGB", (1024, 1024), (8, 13, 26))
            fg = src.resize((1024, 1024), Image.Resampling.LANCZOS)
            bg.paste(fg, (0, 0), fg)
            for png in iconset.glob("*.png"):
                bg.save(png, format="PNG")
            print("Applied iOS 1024x1024 opaque AppIcon")
    except Exception as exc:
        print(f"Warning: could not update iOS AppIcon ({exc})")


def main():
    parser = argparse.ArgumentParser(description="Sync web assets and configure Android/iOS Capacitor projects")
    parser.add_argument("--sync-only", action="store_true", help="Only sync web/ to mobile/www/")
    args = parser.parse_args()

    entry = get_version.load_latest_entry()
    tag, semver, code = get_version.parse_version(entry["version"])
    print(f"Datalog version: tag={tag}, semver={semver}, code={code}")

    sync_web_to_www()
    if not args.sync_only:
        configure_android(semver, code)
        configure_ios(semver, code)


if __name__ == "__main__":
    main()
