# -*- mode: python ; coding: utf-8 -*-
"""
Cross-platform PyInstaller spec for EngFísica Brasil:
- Windows: standalone single-file dist/EngFisicaBrasil.exe
- macOS: standalone dist/EngFisicaBrasil.app bundle
- Linux: standalone single-file dist/EngFisicaBrasil ELF binary
"""

import sys
from pathlib import Path

ROOT = Path(SPECPATH)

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
        icon=str(ROOT / "web" / "icons" / "icon-512.png"),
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
        icon=str(ROOT / "web" / "icons" / "icon-512.png"),
        bundle_identifier="br.engfisica.app",
        info_plist={
            "CFBundleDisplayName": "EngFísica Brasil",
            "CFBundleName": "EngFísica Brasil",
            "CFBundleShortVersionString": "1.9.0",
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
        upx=True,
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
        upx=True,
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
