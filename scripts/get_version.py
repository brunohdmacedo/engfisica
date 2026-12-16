#!/usr/bin/env python3
"""
Single source of truth for EngFísica Brasil version metadata.
Reads the latest entry from web/data/changelog.json (Datalog) so Git tags,
GitHub Releases, macOS .app, Linux .deb, Android .apk and iOS .ipa always
share the exact same version number displayed on the website Datalog.
"""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "web" / "data" / "changelog.json"


def load_latest_entry() -> dict:
    data = json.loads(CHANGELOG.read_text(encoding="utf-8"))
    entries = data.get("entries") or []
    if not entries:
        raise RuntimeError("No entries found in web/data/changelog.json")
    return entries[0]


def parse_version(tag: str) -> tuple[str, str, int]:
    clean_tag = str(tag or "").strip()
    if not clean_tag.startswith("v"):
        clean_tag = f"v{clean_tag}"
    m = re.match(r"^v(\d+)(?:\.(\d+))?(?:\.(\d+))?", clean_tag)
    if not m:
        raise ValueError(f"Unsupported version format in changelog.json: {tag!r}")
    major = int(m.group(1))
    minor = int(m.group(2) or 0)
    patch = int(m.group(3) or 0)
    semver = f"{major}.{minor}.{patch}"
    code = major * 10000 + minor * 100 + patch
    return clean_tag, semver, code


def build_release_notes(entry: dict, tag: str) -> str:
    title = entry.get("title", "Atualização do EngFísica Brasil")
    date = entry.get("date", "")
    items = entry.get("items") or []
    bullets = "\n".join(f"- {it}" for it in items)
    return f"""# EngFísica Brasil {tag} — {title}

> Publicado automaticamente a partir do Datalog (`web/data/changelog.json`, {date}).  
> Site Web/PWA: https://brunohdmacedo.tech/engfisica/

## Novidades ({tag})
{bullets}

## Downloads Inclusos nesta Release
- **🪟 Windows 11/10 (64-bit):** `EngFisicaBrasil.exe` / `EngFisicaBrasil-{tag}-Windows-x64.zip`
- **🍏 macOS (Apple Silicon & Intel):** `EngFisicaBrasil-{tag}-macOS.dmg` / `EngFisicaBrasil-{tag}-macOS.zip`
- **🐧 Linux (x64):** `EngFisicaBrasil-{tag}-Linux-x64.deb` / `EngFisicaBrasil-{tag}-Linux-x64.tar.gz`
- **🤖 Android:** `EngFisicaBrasil-{tag}-Android.apk` (instale diretamente no celular ativando *Fontes desconhecidas*)
- **🍎 iPhone / iPad (iOS):** `EngFisicaBrasil-{tag}-iOS-unsigned.ipa` (AltStore / Sideloadly / TrollStore) ou `EngFisicaBrasil-{tag}-iOS-Xcode.zip` (ou instale em 1 toque via **Safari → Compartilhar → Adicionar à Tela de Início** em https://brunohdmacedo.tech/engfisica/)

### ⚠️ Aviso para macOS (Erro de assinatura / Gatekeeper)
Por ser software livre (GNU AGPL-3.0) sem certificado pago da Apple, após mover `EngFisicaBrasil.app` para `/Applications`, execute no **Terminal**:
```bash
xattr -cr /Applications/EngFisicaBrasil.app
```
"""


def main():
    parser = argparse.ArgumentParser(description="Read EngFísica Brasil version from Datalog (changelog.json)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--tag", action="store_true", help="Exact Datalog tag (e.g. v1.11)")
    group.add_argument("--semver", action="store_true", help="Normalized X.Y.Z semver (e.g. 1.11.0)")
    group.add_argument("--code", action="store_true", help="Monotonic integer versionCode (e.g. 11100)")
    group.add_argument("--notes", action="store_true", help="Markdown release notes from latest Datalog entry")
    args = parser.parse_args()

    entry = load_latest_entry()
    tag, semver, code = parse_version(entry["version"])

    if args.semver:
        print(semver)
    elif args.code:
        print(code)
    elif args.notes:
        print(build_release_notes(entry, tag))
    else:
        print(tag)


if __name__ == "__main__":
    main()
