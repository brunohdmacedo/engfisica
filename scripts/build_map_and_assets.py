#!/usr/bin/env python3
"""
Generates:
1. web/data/brazil-map.json — simplified real vector paths for all 27 Brazilian states
   projected into an 800x820 SVG viewBox with projection bounds for exact city markers.
2. web/assets/campuses/* — local offline campus photos (fetched from Wikimedia Commons
   when available) + bespoke high-contrast offline SVG campus banners for all 11 universities.
Pure Python stdlib, zero external dependencies.
"""

import json
import math
import subprocess
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_OUT = ROOT / "web" / "data" / "brazil-map.json"
CAMPUS_DIR = ROOT / "web" / "assets" / "campuses"
CAMPUS_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "EngFisicaBrasil/1.7 (https://brunohdmacedo.tech/; contact: brunohdmacedo@gmail.com)"

GEOJSON_URLS = [
    "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/brazil-states.geojson",
    "https://raw.githubusercontent.com/giuliano-macedo/geodata-br-states/main/geojson/br_states.json",
]

UF_BY_NAME = {
    "acre": "AC",
    "alagoas": "AL",
    "amapa": "AP",
    "amapá": "AP",
    "amazonas": "AM",
    "bahia": "BA",
    "ceara": "CE",
    "ceará": "CE",
    "distrito federal": "DF",
    "espirito santo": "ES",
    "espírito santo": "ES",
    "goias": "GO",
    "goiás": "GO",
    "maranhao": "MA",
    "maranhão": "MA",
    "mato grosso": "MT",
    "mato grosso do sul": "MS",
    "minas gerais": "MG",
    "para": "PA",
    "pará": "PA",
    "paraiba": "PB",
    "paraíba": "PB",
    "parana": "PR",
    "paraná": "PR",
    "pernambuco": "PE",
    "piaui": "PI",
    "piauí": "PI",
    "rio de janeiro": "RJ",
    "rio grande do norte": "RN",
    "rio grande do sul": "RS",
    "rondonia": "RO",
    "rondônia": "RO",
    "roraima": "RR",
    "santa catarina": "SC",
    "sao paulo": "SP",
    "são paulo": "SP",
    "sergipe": "SE",
    "tocantins": "TO",
}

PROJECTION = {
    "minLon": -74.5,
    "maxLon": -34.2,
    "minLat": -34.2,
    "maxLat": 5.8,
    "width": 800,
    "height": 820,
    "pad": 22,
}

UNIVERSITIES_META = [
    ("ufscar", "UFSCar", "Universidade Federal de São Carlos", "São Carlos", "SP", 2000, "#38bdf8", "Universidade Federal de São Carlos campus"),
    ("usp-eel", "USP · EEL", "USP — Escola de Engenharia de Lorena", "Lorena", "SP", 2013, "#60a5fa", "Escola de Engenharia de Lorena USP"),
    ("unicamp", "UNICAMP", "Universidade Estadual de Campinas", "Campinas", "SP", 2010, "#818cf8", "Instituto de Fisica Gleb Wataghin Unicamp"),
    ("ufrgs", "UFRGS", "Universidade Federal do Rio Grande do Sul", "Porto Alegre", "RS", 2009, "#10b981", "UFRGS Campus do Vale Porto Alegre"),
    ("unila", "UNILA", "Univ. Fed. da Integração Latino-Americana", "Foz do Iguaçu", "PR", 2015, "#14b8a6", "UNILA Foz do Iguacu Parque Tecnologico Itaipu"),
    ("ufla", "UFLA", "Universidade Federal de Lavras", "Lavras", "MG", 2018, "#22c55e", "Universidade Federal de Lavras campus"),
    ("ufvjm", "UFVJM", "UFVJM — Campus Janaúba", "Janaúba", "MG", 2014, "#f59e0b", "UFVJM Campus Janauba"),
    ("ufg", "UFG", "Universidade Federal de Goiás", "Goiânia", "GO", 2010, "#a855f7", "Universidade Federal de Goias Campus Samambaia"),
    ("ufms", "UFMS", "Universidade Federal de Mato Grosso do Sul", "Campo Grande", "MS", 2016, "#06b6d4", "Universidade Federal de Mato Grosso do Sul Campo Grande"),
    ("uems", "UEMS", "Universidade Estadual de Mato Grosso do Sul", "Dourados", "MS", 2007, "#ec4899", "Universidade Estadual de Mato Grosso do Sul Dourados"),
    ("ufopa", "UFOPA", "Universidade Federal do Oeste do Pará", "Santarém", "PA", 2014, "#eab308", "UFOPA Santarem Para"),
]


def http_get(url: str, timeout: int = 18) -> bytes:
    proc = subprocess.run(
        ["curl", "-fsSL", "--max-time", str(timeout), "-A", USER_AGENT, url],
        capture_output=True,
        check=True,
    )
    return proc.stdout


def project_point(lon: float, lat: float) -> tuple[float, float]:
    p = PROJECTION
    usable_w = p["width"] - 2 * p["pad"]
    usable_h = p["height"] - 2 * p["pad"]
    x = p["pad"] + ((lon - p["minLon"]) / (p["maxLon"] - p["minLon"])) * usable_w
    y = p["pad"] + ((p["maxLat"] - lat) / (p["maxLat"] - p["minLat"])) * usable_h
    return round(x, 1), round(y, 1)


def perp_dist(pt, a, b) -> float:
    x, y = pt
    x1, y1 = a
    x2, y2 = b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def simplify_ring(pts, tol: float = 0.14):
    if len(pts) <= 4:
        return pts

    def dp(arr):
        if len(arr) <= 2:
            return arr
        max_d = -1.0
        idx = 0
        for i in range(1, len(arr) - 1):
            d = perp_dist(arr[i], arr[0], arr[-1])
            if d > max_d:
                max_d = d
                idx = i
        if max_d > tol:
            left = dp(arr[: idx + 1])
            right = dp(arr[idx:])
            return left[:-1] + right
        return [arr[0], arr[-1]]

    out = dp(pts)
    return out if len(out) >= 4 else pts


def polygon_area_and_centroid(ring_xy):
    area = 0.0
    cx = 0.0
    cy = 0.0
    n = len(ring_xy)
    for i in range(n - 1):
        x0, y0 = ring_xy[i]
        x1, y1 = ring_xy[i + 1]
        cross = x0 * y1 - x1 * y0
        area += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    area *= 0.5
    if abs(area) < 1e-3:
        xs = [p[0] for p in ring_xy]
        ys = [p[1] for p in ring_xy]
        return 0.0, round(sum(xs) / max(len(xs), 1), 1), round(sum(ys) / max(len(ys), 1), 1)
    return abs(area), round(cx / (6.0 * area), 1), round(cy / (6.0 * area), 1)


def build_brazil_map():
    raw_geo = None
    for url in GEOJSON_URLS:
        try:
            raw_geo = json.loads(http_get(url).decode("utf-8"))
            print(f"Downloaded Brazil GeoJSON from {url}")
            break
        except Exception as err:
            print(f"GeoJSON source failed ({url}): {err}")
    if not raw_geo:
        raise RuntimeError("Could not download Brazil states GeoJSON from any source.")

    states_out = []
    for feat in raw_geo.get("features", []):
        props = feat.get("properties") or {}
        uf = (props.get("sigla") or props.get("UF") or props.get("code") or props.get("uf") or "").strip().upper()
        name = (props.get("name") or props.get("NAME_1") or props.get("estado") or uf).strip()
        if not uf or len(uf) != 2:
            uf = UF_BY_NAME.get(name.lower(), uf)
        if not uf or len(uf) != 2:
            continue

        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polygons = [coords] if gtype == "Polygon" else coords if gtype == "MultiPolygon" else []

        path_parts = []
        best_area = -1.0
        best_centroid = (400.0, 400.0)

        for poly in polygons:
            if not poly:
                continue
            outer = poly[0]
            simp = simplify_ring([(pt[0], pt[1]) for pt in outer], tol=0.14)
            ring_xy = [project_point(lon, lat) for lon, lat in simp]
            if len(ring_xy) < 3:
                continue
            area, cx, cy = polygon_area_and_centroid(ring_xy)
            if area < 6.0 and len(polygons) > 1:
                continue  # skip tiny offshore islets
            if area > best_area:
                best_area = area
                best_centroid = (cx, cy)
            cmds = [f"M{ring_xy[0][0]},{ring_xy[0][1]}"] + [f"L{x},{y}" for x, y in ring_xy[1:]] + ["Z"]
            path_parts.append("".join(cmds))

        if path_parts:
            states_out.append(
                {
                    "uf": uf,
                    "name": name,
                    "lx": best_centroid[0],
                    "ly": best_centroid[1],
                    "path": " ".join(path_parts),
                }
            )

    states_out.sort(key=lambda s: s["uf"])
    payload = {"projection": PROJECTION, "states": states_out}
    MAP_OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {MAP_OUT} ({len(states_out)} states, {MAP_OUT.stat().st_size // 1024} KB)")
    return len(states_out)


def fetch_wikimedia_campus_photo(univ_id: str, query: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": "6",
            "gsrlimit": "6",
            "prop": "imageinfo",
            "iiprop": "url|mime|extmetadata",
            "iiurlwidth": "600",
            "format": "json",
        }
    )
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    try:
        data = json.loads(http_get(url, timeout=14).decode("utf-8"))
        pages = list((data.get("query") or {}).get("pages", {}).values())
        for page in pages:
            title = (page.get("title") or "").lower()
            if any(bad in title for bad in ("logo", "brasao", "brasão", "mapa", "flag", "bandeira", "escudo", ".svg", ".pdf", "diagrama")):
                continue
            ii = (page.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            thumb = ii.get("thumburl") or ii.get("url")
            if not thumb or mime not in ("image/jpeg", "image/png"):
                continue
            img_bytes = http_get(thumb, timeout=14)
            is_jpg = img_bytes.startswith(b"\xff\xd8\xff")
            is_png = img_bytes.startswith(b"\x89PNG\r\n\x1a\n")
            if not (is_jpg or is_png) or len(img_bytes) > 220_000 or len(img_bytes) < 5_000:
                continue
            ext = "jpg" if is_jpg else "png"
            out_file = CAMPUS_DIR / f"{univ_id}-1.{ext}"
            out_file.write_bytes(img_bytes)
            print(f"  Saved Wikimedia photo: {out_file.name} ({len(img_bytes) // 1024} KB)")
            return {
                "src": f"./assets/campuses/{out_file.name}",
                "caption": f"Vista fotográfica — {page.get('title', '').replace('File:', '').rsplit('.', 1)[0]}",
                "credit": "Wikimedia Commons (uso offline local)",
            }
    except Exception as err:
        print(f"  Wikimedia lookup skipped for {univ_id}: {err}")
    return None


def write_svg_campus_card(univ_id: str, acronym: str, name: str, city: str, state: str, year: int, color: str) -> dict:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="640" height="360">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#080d1a"/>
      <stop offset="100%" stop-color="#13203d"/>
    </linearGradient>
    <linearGradient id="acc" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{color}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#818cf8" stop-opacity="0.9"/>
    </linearGradient>
  </defs>
  <rect width="640" height="360" fill="url(#bg)"/>
  <g stroke="rgba(148,163,184,0.12)" stroke-width="1">
    <path d="M0 60H640M0 120H640M0 180H640M0 240H640M0 300H640"/>
    <path d="M80 0V360M160 0V360M240 0V360M320 0V360M400 0V360M480 0V360M560 0V360"/>
  </g>
  <g transform="translate(510,115)" opacity="0.45">
    <ellipse rx="78" ry="26" fill="none" stroke="{color}" stroke-width="2.5" transform="rotate(28)"/>
    <ellipse rx="78" ry="26" fill="none" stroke="#818cf8" stroke-width="2.5" transform="rotate(-28)"/>
    <ellipse rx="78" ry="26" fill="none" stroke="#10b981" stroke-width="2" transform="rotate(90)"/>
    <circle r="7" fill="{color}"/>
  </g>
  <!-- Stylized academic laboratory skyline -->
  <g fill="rgba(18,28,52,0.92)" stroke="{color}" stroke-opacity="0.4" stroke-width="1.5">
    <rect x="34" y="218" width="110" height="106" rx="4"/>
    <rect x="156" y="182" width="150" height="142" rx="4"/>
    <rect x="318" y="206" width="130" height="118" rx="4"/>
    <rect x="460" y="232" width="146" height="92" rx="4"/>
  </g>
  <g fill="{color}" fill-opacity="0.32">
    <rect x="52" y="238" width="22" height="14" rx="2"/><rect x="86" y="238" width="22" height="14" rx="2"/>
    <rect x="52" y="264" width="22" height="14" rx="2"/><rect x="86" y="264" width="22" height="14" rx="2"/>
    <rect x="176" y="202" width="26" height="16" rx="2"/><rect x="216" y="202" width="26" height="16" rx="2"/><rect x="256" y="202" width="26" height="16" rx="2"/>
    <rect x="176" y="232" width="26" height="16" rx="2"/><rect x="216" y="232" width="26" height="16" rx="2"/><rect x="256" y="232" width="26" height="16" rx="2"/>
    <rect x="336" y="226" width="28" height="16" rx="2"/><rect x="378" y="226" width="28" height="16" rx="2"/>
  </g>
  <rect x="0" y="324" width="640" height="36" fill="rgba(8,13,26,0.92)"/>
  <rect x="34" y="32" width="140" height="30" rx="15" fill="url(#acc)"/>
  <text x="104" y="52" text-anchor="middle" fill="#06101f" font-family="Inter,Segoe UI,sans-serif" font-weight="800" font-size="14">{acronym}</text>
  <text x="34" y="98" fill="#f1f5f9" font-family="Inter,Segoe UI,sans-serif" font-weight="700" font-size="22">{name[:44]}</text>
  <text x="34" y="128" fill="#94a3b8" font-family="Inter,Segoe UI,sans-serif" font-size="15">Engenharia Física · {city}/{state} · Desde {year}</text>
  <text x="34" y="347" fill="#cbd5e1" font-family="JetBrains Mono,monospace" font-size="12">CAMPUS &amp; LABORATÓRIOS · ENGFÍSICA BRASIL (OFFLINE)</text>
</svg>
"""
    out_file = CAMPUS_DIR / f"{univ_id}-campus.svg"
    out_file.write_text(svg, encoding="utf-8")
    return {
        "src": f"./assets/campuses/{out_file.name}",
        "caption": f"Cartão ilustrativo do campus — {acronym} ({city}/{state})",
        "credit": "EngFísica Brasil (SVG offline)",
    }


def main():
    count = build_brazil_map()
    assert count == 27, f"Expected 27 states, got {count}"

    manifest = {}
    for uid, acronym, name, city, state, year, color, query in UNIVERSITIES_META:
        print(f"Processing campus visuals for {acronym} ({city}/{state})...")
        photos = []
        wm = fetch_wikimedia_campus_photo(uid, query)
        if wm:
            photos.append(wm)
        photos.append(write_svg_campus_card(uid, acronym, name, city, state, year, color))
        manifest[uid] = photos

    manifest_out = CAMPUS_DIR / "_manifest.json"
    manifest_out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved campus asset manifest:", manifest_out)


if __name__ == "__main__":
    main()
