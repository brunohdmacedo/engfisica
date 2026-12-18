#!/usr/bin/env python3
"""
Sincroniza o feed público do canal YouTube @brunohdmacedo (RSS oficial)
baixando as miniaturas localmente para uso 100% offline em web/assets/social/,
e gera os cartões visuais offline do Instagram @brunohdmacedo em web/data/social-feed.json.
"""

import html
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOCIAL_DIR = ROOT / "web" / "assets" / "social"
SOCIAL_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = ROOT / "web" / "data" / "social-feed.json"

YT_CHANNEL_ID = "UC8K_vQQT6qDPo6myPOIsSpg"
YT_HANDLE = "@brunohdmacedo"
YT_CHANNEL_URL = "https://www.youtube.com/@brunohdmacedo"
IG_HANDLE = "@brunohdmacedo"
IG_URL = "https://www.instagram.com/brunohdmacedo/"

INSTAGRAM_POSTS = [
    {
        "id": "ig-engfisica-unila",
        "tag": "Engenharia Física · UNILA",
        "title": "Rotina na Engenharia Física & PPGFISA",
        "caption": "Bastidores da graduação em Engenharia Física e do mestrado em Física Aplicada (PPGFISA · UNILA) em Foz do Iguaçu.",
        "hashtags": "#EngenhariaFisica #UNILA #PPGFISA",
        "accent": "#38bdf8",
        "accent2": "#818cf8",
        "icon": "⚛️",
        "url": IG_URL,
    },
    {
        "id": "ig-studyvlog",
        "tag": "StudyVlog & Foco",
        "title": "Estudos, Listas & Pomodoro",
        "caption": "Organização semanal de aulas, listas de Cálculo, Eletromagnetismo, Mecânica Quântica e maratonas de estudo.",
        "hashtags": "#StudyVlog #Fisica #Engenharia",
        "accent": "#10b981",
        "accent2": "#38bdf8",
        "icon": "⏱️",
        "url": IG_URL,
    },
    {
        "id": "ig-simulacoes",
        "tag": "Física Computacional",
        "title": "Simulações, DFT & Programação",
        "caption": "Modelagem física, simulações numéricas, Python científico e visualizações do universo e de sistemas quânticos.",
        "hashtags": "#FisicaComputacional #Python #DFT",
        "accent": "#818cf8",
        "accent2": "#ec4899",
        "icon": "💻",
        "url": IG_URL,
    },
    {
        "id": "ig-capivatech",
        "tag": "Capivatech · Open Source",
        "title": "Software Livre para Estudantes",
        "caption": "Projetos abertos da Capivatech (EngFísica Brasil, CapivaTeX e ferramentas livres sob AGPL-3.0 sem telemetria).",
        "hashtags": "#Capivatech #OpenSource #AGPL",
        "accent": "#06b6d4",
        "accent2": "#10b981",
        "icon": "🦫",
        "url": IG_URL,
    },
    {
        "id": "ig-lab-optica",
        "tag": "Laboratório & Ciência",
        "title": "Experimentos, Óptica & Materiais",
        "caption": "Instrumentação científica, bancada experimental e divulgação de física aplicada no dia a dia universitário.",
        "hashtags": "#Laboratorio #Ciencia #STEM",
        "accent": "#f59e0b",
        "accent2": "#ef4444",
        "icon": "🔬",
        "url": IG_URL,
    },
    {
        "id": "ig-foz-unila",
        "tag": "Tríplice Fronteira",
        "title": "Foz do Iguaçu · Vida Acadêmica",
        "caption": "Pesquisa, integração latino-americana e tecnologia na tríplice fronteira. Acompanhe os novos posts e reels!",
        "hashtags": "#FozDoIguacu #UniversidadePublica",
        "accent": "#a855f7",
        "accent2": "#38bdf8",
        "icon": "🌍",
        "url": IG_URL,
    },
]


def http_get(url: str, timeout: int = 14) -> bytes:
    proc = subprocess.run(
        ["curl", "-fsSL", "--max-time", str(timeout), "-A", "Mozilla/5.0", url],
        capture_output=True,
        check=True,
    )
    return proc.stdout


def write_ig_card_svg(post: dict) -> str:
    c1 = post["accent"]
    c2 = post["accent2"]
    tag = html.escape(post["tag"][:38])
    title = html.escape(post["title"][:32])
    tags = html.escape(post["hashtags"][:42])
    cap = html.escape(post["caption"][:46])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480" width="480" height="480">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070c1a"/>
      <stop offset="55%" stop-color="#0f1d38"/>
      <stop offset="100%" stop-color="#181b3a"/>
    </linearGradient>
    <radialGradient id="glow" cx="78%" cy="22%" r="55%">
      <stop offset="0%" stop-color="{c1}" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="{c1}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="igRing" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#f59e0b"/>
      <stop offset="50%" stop-color="#ec4899"/>
      <stop offset="100%" stop-color="#8b5cf6"/>
    </linearGradient>
  </defs>
  <rect width="480" height="480" fill="url(#bg)"/>
  <rect width="480" height="480" fill="url(#glow)"/>
  <g stroke="{c1}" stroke-opacity="0.14" stroke-width="1">
    <path d="M0 96H480M0 192H480M0 288H480M0 384H480"/>
    <path d="M96 0V480M192 0V480M288 0V480M384 0V480"/>
  </g>
  <g transform="translate(355,145)" opacity="0.45">
    <ellipse rx="96" ry="36" fill="none" stroke="{c1}" stroke-width="2.2" transform="rotate(28)"/>
    <ellipse rx="96" ry="36" fill="none" stroke="{c2}" stroke-width="2.2" transform="rotate(-28)"/>
    <circle r="7" fill="{c1}"/>
  </g>
  <rect x="28" y="28" width="218" height="32" rx="16" fill="rgba(8,13,26,0.78)" stroke="url(#igRing)" stroke-width="1.6"/>
  <text x="137" y="49" text-anchor="middle" fill="#f8fafc" font-family="Inter,Segoe UI,sans-serif" font-size="13" font-weight="700">@brunohdmacedo</text>
  <rect x="28" y="250" width="424" height="196" rx="18" fill="rgba(8,13,26,0.82)" stroke="{c1}" stroke-opacity="0.35" stroke-width="1.2"/>
  <text x="50" y="288" fill="{c1}" font-family="JetBrains Mono,monospace" font-size="13" font-weight="700">{tag}</text>
  <text x="50" y="330" fill="#f8fafc" font-family="Inter,Segoe UI,sans-serif" font-size="22" font-weight="800">{title}</text>
  <text x="50" y="362" fill="#cbd5e1" font-family="Inter,Segoe UI,sans-serif" font-size="14">{cap}...</text>
  <text x="50" y="422" fill="{c2}" font-family="JetBrains Mono,monospace" font-size="13" font-weight="600">{tags}</text>
</svg>
"""
    out = SOCIAL_DIR / f"{post['id']}.svg"
    out.write_text(svg, encoding="utf-8")
    return f"./assets/social/{out.name}"


def fetch_youtube_videos(limit: int = 8) -> list[dict]:
    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL_ID}"
    raw = http_get(rss_url, timeout=14)
    root = ET.fromstring(raw)
    ns = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}

    videos = []
    for entry in root.findall("atom:entry", ns)[:limit]:
        vid = (entry.findtext("yt:videoId", "", ns) or "").strip()
        title = (entry.findtext("atom:title", "", ns) or "").strip()
        published = (entry.findtext("atom:published", "", ns) or "")[:10]
        if not vid or not title:
            continue

        thumb_file = SOCIAL_DIR / f"yt-{vid}.jpg"
        if not (thumb_file.exists() and thumb_file.stat().st_size > 2000):
            for variant in ("hqdefault.jpg", "mqdefault.jpg"):
                try:
                    img = http_get(f"https://i.ytimg.com/vi/{vid}/{variant}", timeout=12)
                    if img.startswith(b"\xff\xd8\xff") and len(img) > 2000:
                        thumb_file.write_bytes(img)
                        print(f"  [YT] {vid}: {thumb_file.name} ({len(img) // 1024} KB)")
                        break
                except Exception:
                    pass

        videos.append(
            {
                "id": vid,
                "title": title,
                "publishedAt": published,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "thumbnail": f"./assets/social/{thumb_file.name}" if thumb_file.exists() else "./icons/icon-512.png",
            }
        )
    return videos


def main():
    videos = fetch_youtube_videos(limit=8)
    ig_items = []
    for post in INSTAGRAM_POSTS:
        img_rel = write_ig_card_svg(post)
        ig_items.append(
            {
                "id": post["id"],
                "tag": post["tag"],
                "title": post["title"],
                "caption": post["caption"],
                "hashtags": post["hashtags"],
                "icon": post["icon"],
                "image": img_rel,
                "url": post["url"],
            }
        )

    payload = {
        "updatedAt": "2026-12-18",
        "youtube": {
            "channelId": YT_CHANNEL_ID,
            "channelName": "Bruno Macedo",
            "handle": YT_HANDLE,
            "url": YT_CHANNEL_URL,
            "videos": videos,
        },
        "instagram": {
            "handle": IG_HANDLE,
            "displayName": "Bruno H. D. Macedo",
            "url": IG_URL,
            "avatar": "./icons/autor.png",
            "posts": ig_items,
        },
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}: {len(videos)} YouTube videos + {len(ig_items)} Instagram posts")


if __name__ == "__main__":
    main()
