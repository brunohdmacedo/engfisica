# -*- mode: python ; coding: utf-8 -*-
"""
Cross-platform PyInstaller spec for EngFísica Brasil:
- Windows: standalone single-file dist/EngFisicaBrasil.exe
- macOS: standalone dist/EngFisicaBrasil.app bundle
- Linux: standalone single-file dist/EngFisicaBrasil ELF binary
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH)


def _read_datalog_semver() -> str:
    try:
        data = json.loads((ROOT / "web" / "data" / "changelog.json").read_text(encoding="utf-8"))
        ver = str((data.get("entries") or [{}])[0].get("version", "v1.11")).strip()
        m = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", ver)
        if m:
            return f"{int(m.group(1))}.{int(m.group(2) or 0)}.{int(m.group(3) or 0)}"
    except Exception:
        pass
    return "1.11.0"


APP_SEMVER = _read_datalog_semver()

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "web"), "web"),
        (str(ROOT / "assets"), "assets"),
    ],
    hiddenimports=["server"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="EngFisicaBrasil",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        icon=str(ROOT / "assets" / "engfisica.icns"),
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name="EngFisicaBrasil",
    )
    app = BUNDLE(
        coll,
        name="EngFisicaBrasil.app",
        icon=str(ROOT / "assets" / "engfisica.icns"),
        bundle_identifier="br.engfisica.app",
        info_plist={
            "CFBundleDisplayName": "EngFísica Brasil",
            "CFBundleName": "EngFísica Brasil",
            "CFBundleShortVersionString": APP_SEMVER,
            "NSHighResolutionCapable": True,
        },
    )
elif sys.platform.startswith("linux"):
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="EngFisicaBrasil",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="EngFisicaBrasil",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=str(ROOT / "assets" / "engfisica.ico"),
    )
