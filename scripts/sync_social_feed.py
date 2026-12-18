#!/usr/bin/env python3
"""
Sincroniza o feed público do canal YouTube @brunohdmacedo (RSS oficial)
e os posts/reels reais do Instagram @brunohdmacedo:
- Se INSTAGRAM_ACCESS_TOKEN estiver definido (GitHub Secret / Meta Graph API),
  busca automaticamente os posts mais recentes via graph.instagram.com/me/media.
- Caso contrário, sincroniza os 8 posts/reels reais configurados via endpoint
  oficial de embed do Instagram (/embed/captioned/), baixando fotos e legendas
  reais localmente para funcionamento 100% offline em web/assets/social/.
"""

import html
import io
import json
import os
import re
import subprocess
import time
import urllib.parse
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

# 8 posts/reels reais de @brunohdmacedo
CURATED_INSTAGRAM_URLS = [
    ("p", "DOuzyOjjbbb"),
    ("reel", "Dd3uA64yi6l"),
    ("p", "DQptaO1ATNw"),
    ("p", "DcONn-gjlxf"),
    ("p", "DdO4VjRlFPT"),
    ("p", "DfgSJ_UlwEU"),
    ("p", "DdnPZw7Fzji"),
    ("p", "De5sTgKyDQL"),
]


def http_get(url: str, timeout: int = 16) -> bytes:
    proc = subprocess.run(
        ["curl", "-fsSL", "--max-time", str(timeout), "-A", "Mozilla/5.0", url],
        capture_output=True,
        check=True,
    )
    return proc.stdout


def save_image_as_jpg_or_native(img_bytes: bytes, base_name: str) -> str | None:
    if not img_bytes or len(img_bytes) < 1500:
        return None
    # Try Pillow conversion to clean RGB JPEG (universal Safari/iOS/Android/Desktop support)
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(img_bytes))
        if im.mode != "RGB":
            im = im.convert("RGB")
        im.thumbnail((720, 720), Image.Resampling.LANCZOS)
        out = SOCIAL_DIR / f"{base_name}.jpg"
        im.save(out, format="JPEG", quality=84, optimize=True)
        return f"./assets/social/{out.name}"
    except Exception:
        pass

    if img_bytes.startswith(b"\xff\xd8\xff"):
        out = SOCIAL_DIR / f"{base_name}.jpg"
        out.write_bytes(img_bytes)
        return f"./assets/social/{out.name}"
    if img_bytes.startswith(b"RIFF") and img_bytes[8:12] == b"WEBP":
        out = SOCIAL_DIR / f"{base_name}.webp"
        out.write_bytes(img_bytes)
        return f"./assets/social/{out.name}"
    if img_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        out = SOCIAL_DIR / f"{base_name}.png"
        out.write_bytes(img_bytes)
        return f"./assets/social/{out.name}"
    return None


def write_fallback_ig_svg(code: str, kind: str, caption: str) -> str:
    badge = "REEL" if kind == "reel" else "POST"
    cap_clean = html.escape((caption or "Post oficial de @brunohdmacedo no Instagram")[:44])
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480" width="480" height="480">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070c1a"/>
      <stop offset="100%" stop-color="#1a1638"/>
    </linearGradient>
  </defs>
  <rect width="480" height="480" fill="url(#bg)"/>
  <rect x="28" y="28" width="210" height="32" rx="16" fill="rgba(8,13,26,0.8)" stroke="#ec4899" stroke-width="1.5"/>
  <text x="133" y="49" text-anchor="middle" fill="#f8fafc" font-family="Inter,Segoe UI,sans-serif" font-size="13" font-weight="700">@brunohdmacedo · {badge}</text>
  <text x="36" y="250" fill="#f8fafc" font-family="Inter,Segoe UI,sans-serif" font-size="18" font-weight="700">{cap_clean}...</text>
  <text x="36" y="432" fill="#38bdf8" font-family="JetBrains Mono,monospace" font-size="13">instagram.com/brunohdmacedo/{kind}/{html.escape(code)}/</text>
</svg>
"""
    out = SOCIAL_DIR / f"ig-{code}.svg"
    out.write_text(svg, encoding="utf-8")
    return f"./assets/social/{out.name}"


def clean_caption(raw_html: str) -> tuple[str, str]:
    txt = re.sub(r"<br\s*/?>", " ", raw_html, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    # Strip leading username & trailing "View all ... comments" / "Ver todos ..."
    txt = re.sub(r"^brunohdmacedo\s*", "", txt, flags=re.I)
    txt = re.sub(r"(Ver todos os \d+ comentários|View all \d+ comments|Add a comment\.{3}|Adicione um comentário\.{3}).*$", "", txt, flags=re.I).strip()
    tags = " ".join(re.findall(r"#[\wÀ-ÿ]+", txt)[:4])
    return txt[:240], tags


def fetch_instagram_via_graph_api(token: str, limit: int = 10) -> list[dict] | None:
    params = urllib.parse.urlencode(
        {
            "fields": "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp",
            "limit": str(limit),
            "access_token": token,
        }
    )
    try:
        raw = http_get(f"https://graph.instagram.com/me/media?{params}", timeout=16)
        data = json.loads(raw.decode("utf-8"))
        items = data.get("data") or []
        if not items:
            return None
        out_posts = []
        for it in items:
            pid = str(it.get("id") or "").strip()
            permalink = str(it.get("permalink") or IG_URL).strip()
            mtype = str(it.get("media_type") or "IMAGE").upper()
            kind = "reel" if mtype == "VIDEO" or "/reel/" in permalink else "p"
            media_src = it.get("thumbnail_url") if mtype == "VIDEO" else it.get("media_url")
            caption = str(it.get("caption") or "").strip()
            tags = " ".join(re.findall(r"#[\wÀ-ÿ]+", caption)[:4])
            img_rel = None
            if media_src:
                try:
                    img_rel = save_image_as_jpg_or_native(http_get(media_src, timeout=14), f"ig-api-{pid}")
                except Exception:
                    pass
            m_code = re.search(r"/(p|reel)/([^/]+)/?", permalink)
            code = m_code.group(2) if m_code else pid
            embed_url = f"https://www.instagram.com/{kind}/{code}/embed/captioned/" if m_code else permalink
            out_posts.append(
                {
                    "id": f"ig-{code}",
                    "code": code,
                    "kind": kind,
                    "tag": "🎬 Reel" if kind == "reel" else "📸 Post",
                    "title": (caption[:72] + ("..." if len(caption) > 72 else "")) if caption else f"Post @brunohdmacedo ({code})",
                    "caption": caption[:240] or "Confira o post completo no Instagram @brunohdmacedo.",
                    "hashtags": tags,
                    "icon": "🎬" if kind == "reel" else "📸",
                    "image": img_rel or write_fallback_ig_svg(code, kind, caption),
                    "url": permalink,
                    "embedUrl": embed_url,
                    "publishedAt": str(it.get("timestamp") or "")[:10],
                    "source": "instagram_graph_api",
                }
            )
        print(f"Synced {len(out_posts)} Instagram posts via Meta Graph API")
        return out_posts
    except Exception as exc:
        print(f"Instagram Graph API skipped/failed: {exc}")
        return None


def fetch_curated_instagram_posts() -> list[dict]:
    posts = []
    for kind, code in CURATED_INSTAGRAM_URLS:
        post_url = f"https://www.instagram.com/brunohdmacedo/{kind}/{code}/"
        embed_url = f"https://www.instagram.com/{kind}/{code}/embed/captioned/"
        existing_jpg = SOCIAL_DIR / f"ig-{code}.jpg"

        caption_txt = ""
        hashtags = ""
        img_rel = f"./assets/social/{existing_jpg.name}" if (existing_jpg.exists() and existing_jpg.stat().st_size > 2000) else None

        try:
            time.sleep(0.35)
            embed_html = http_get(embed_url, timeout=16).decode("utf-8", errors="ignore")
            cap_m = re.search(r'class="Caption"[^>]*>(.*?)</div>', embed_html, re.S)
            if cap_m:
                caption_txt, hashtags = clean_caption(cap_m.group(1))

            if not img_rel:
                img_m = (
                    re.search(r'<img[^>]*class="[^"]*EmbeddedMediaImage[^"]*"[^>]*src="([^"]+)"', embed_html)
                    or re.search(r'src="([^"]+)"[^>]*class="[^"]*EmbeddedMediaImage[^"]*"', embed_html)
                )
                if img_m:
                    img_url = html.unescape(img_m.group(1))
                    img_bytes = http_get(img_url, timeout=16)
                    img_rel = save_image_as_jpg_or_native(img_bytes, f"ig-{code}")
                    if img_rel:
                        print(f"  [IG] {kind}/{code}: {img_rel} ({len(img_bytes) // 1024} KB raw)")
        except Exception as exc:
            print(f"  [IG-WARN] {kind}/{code}: {exc}")

        if not img_rel:
            img_rel = write_fallback_ig_svg(code, kind, caption_txt)

        if not caption_txt:
            caption_txt = "Confira a publicação completa no perfil @brunohdmacedo no Instagram."

        posts.append(
            {
                "id": f"ig-{code}",
                "code": code,
                "kind": kind,
                "tag": "🎬 Reel · @brunohdmacedo" if kind == "reel" else "📸 Post · @brunohdmacedo",
                "title": caption_txt[:68] + ("..." if len(caption_txt) > 68 else ""),
                "caption": caption_txt,
                "hashtags": hashtags or "#EngenhariaFisica #UNILA",
                "icon": "🎬" if kind == "reel" else "📸",
                "image": img_rel,
                "url": post_url,
                "embedUrl": embed_url,
                "source": "instagram_embed",
            }
        )
    return posts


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

    ig_token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    ig_items = fetch_instagram_via_graph_api(ig_token, limit=10) if ig_token else None
    if not ig_items:
        ig_items = fetch_curated_instagram_posts()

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
