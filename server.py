#!/usr/bin/env python3
"""
EngFísica Brasil — Python stdlib HTTP server + SQLite backend + RFC 5545 .ics export
+ Google OAuth 2.0 (PKCE S256) + Encrypted Token Vault + HttpOnly Cookie & CSRF Protection.
Zero external dependencies required.
"""

import argparse
import base64
import contextlib
import datetime as dt
import hashlib
import hmac
import json
import mimetypes
import os
import secrets
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
WEB_DIR = BUNDLE_DIR / "web"
DEFAULT_DB_PATH = ROOT_DIR / "data" / "engfisica.db"

DEMO_EMAIL = "demo@engfisica.br"
DEMO_PASSWORD = "engfisica2026"

SID_COOKIE = "engfisica_sid"
CSRF_COOKIE = "engfisica_csrf"
SESSION_TTL_SECONDS = 30 * 24 * 3600

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GOOGLE_CALENDAR_EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
GOOGLE_CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"

# In-memory sliding-window rate limiter (IP -> timestamps)
_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW_SEC = 300


def reset_rate_limiter():
    with _RATE_LOCK:
        _RATE_BUCKETS.clear()


def check_rate_limit(client_ip: str, action: str) -> bool:
    key = f"{action}:{client_ip}"
    now = time.monotonic()
    with _RATE_LOCK:
        bucket = _RATE_BUCKETS[key]
        while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SEC:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_MAX:
            return False
        bucket.append(now)
        return True


RELEASES_URL = "https://api.github.com/repos/brunohdmacedo/engfisica/releases/latest"
DOWNLOAD_PREFIX = "https://github.com/brunohdmacedo/engfisica/releases/download/"


def _version_tuple(v: str) -> tuple:
    import re
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4])


def current_version() -> str:
    try:
        data = json.loads((WEB_DIR / "data" / "changelog.json").read_text(encoding="utf-8"))
        return str(data["entries"][0]["version"])
    except Exception:
        return ""


def pick_release_asset(assets: list, platform: str) -> dict | None:
    """Arquivo do Release para o sistema (zip no Windows, dmg no macOS, tar.gz no Linux)."""
    import re
    pattern = {"win32": r"-Windows-x64\.zip$", "darwin": r"-macOS\.dmg$"}.get(platform, r"-Linux-x64\.tar\.gz$")
    return next((a for a in assets if re.search(pattern, a.get("name", ""))), None)


def check_update(current: str, platform: str | None = None, fetch=None) -> dict | None:
    """Última versão publicada no GitHub se for maior que a instalada; None se já está atualizada."""
    platform = platform or sys.platform
    if fetch is None:
        def fetch(url):
            req = urllib.request.Request(url, headers={"User-Agent": "EngFisicaBrasil", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                return json.load(r)
    rel = fetch(RELEASES_URL)
    latest = str(rel.get("tag_name", ""))
    if not latest or not current or _version_tuple(latest) <= _version_tuple(current):
        return None
    asset = pick_release_asset(rel.get("assets", []), platform)
    url = asset.get("browser_download_url", "") if asset else ""
    return {"version": latest, "page": rel.get("html_url", ""), "name": asset.get("name", "") if asset else "",
            "url": url if url.startswith(DOWNLOAD_PREFIX) else "", "sha256": str(asset.get("digest", "")).replace("sha256:", "") if asset else ""}


def get_db_path() -> Path:
    env_path = os.environ.get("ENGFISICA_DB_PATH")
    if env_path:
        return Path(env_path)
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "EngFisicaBrasil" / "engfisica.db"
        return Path.home() / ".engfisica-brasil" / "engfisica.db"
    return DEFAULT_DB_PATH


def get_data_dir() -> Path:
    d = get_db_path().parent
    d.mkdir(parents=True, exist_ok=True)
    return d


def _get_master_key() -> bytes:
    env_secret = os.environ.get("ENGFISICA_SECRET_KEY", "").strip()
    if env_secret:
        return hashlib.sha256(env_secret.encode("utf-8")).digest()
    key_file = get_data_dir() / ".secret_key"
    if key_file.exists():
        raw = key_file.read_text(encoding="utf-8").strip()
        if raw:
            return hashlib.sha256(raw.encode("utf-8")).digest()
    new_secret = secrets.token_hex(32)
    key_file.write_text(new_secret, encoding="utf-8")
    try:
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    return hashlib.sha256(new_secret.encode("utf-8")).digest()


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    total = 0
    while total < length:
        block = hmac.new(enc_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        blocks.append(block)
        total += len(block)
        counter += 1
    return b"".join(blocks)[:length]


def encrypt_secret(plaintext: str) -> str:
    if plaintext == "":
        return ""
    master = _get_master_key()
    enc_key = hmac.new(master, b"enc-key-v1", hashlib.sha256).digest()
    mac_key = hmac.new(master, b"mac-key-v1", hashlib.sha256).digest()
    nonce = secrets.token_bytes(16)
    pt_bytes = plaintext.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(pt_bytes))
    ct = bytes(a ^ b for a, b in zip(pt_bytes, stream))
    tag = hmac.new(mac_key, b"v1" + nonce + ct, hashlib.sha256).digest()
    return ":".join(
        [
            "v1",
            base64.urlsafe_b64encode(nonce).decode("ascii"),
            base64.urlsafe_b64encode(ct).decode("ascii"),
            base64.urlsafe_b64encode(tag).decode("ascii"),
        ]
    )


def decrypt_secret(token: str) -> str:
    if not token:
        return ""
    parts = token.split(":")
    if len(parts) != 4 or parts[0] != "v1":
        raise ValueError("Formato de segredo criptografado inválido.")
    nonce = base64.urlsafe_b64decode(parts[1].encode("ascii"))
    ct = base64.urlsafe_b64decode(parts[2].encode("ascii"))
    tag = base64.urlsafe_b64decode(parts[3].encode("ascii"))

    master = _get_master_key()
    enc_key = hmac.new(master, b"enc-key-v1", hashlib.sha256).digest()
    mac_key = hmac.new(master, b"mac-key-v1", hashlib.sha256).digest()
    expected_tag = hmac.new(mac_key, b"v1" + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Falha de integridade ao descriptografar token.")
    stream = _keystream(enc_key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    return pt.decode("utf-8")


def hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@contextlib.contextmanager
def get_conn():
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return dk.hex(), salt


def verify_password(password: str, expected_hash: str, salt: str) -> bool:
    candidate, _ = hash_password(password, salt)
    return hmac.compare_digest(candidate, expected_hash)


def _ensure_user_columns(conn: sqlite3.Connection):
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    migrations = [
        ("google_sub", "ALTER TABLE users ADD COLUMN google_sub TEXT"),
        ("avatar_url", "ALTER TABLE users ADD COLUMN avatar_url TEXT NOT NULL DEFAULT ''"),
        ("auth_provider", "ALTER TABLE users ADD COLUMN auth_provider TEXT NOT NULL DEFAULT 'local'"),
        ("google_connected", "ALTER TABLE users ADD COLUMN google_connected INTEGER NOT NULL DEFAULT 0"),
        ("google_calendar_scope", "ALTER TABLE users ADD COLUMN google_calendar_scope INTEGER NOT NULL DEFAULT 0"),
    ]
    for col, sql in migrations:
        if col not in cols:
            conn.execute(sql)
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google_sub ON users(google_sub) WHERE google_sub IS NOT NULL"
    )


def init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                university_id TEXT NOT NULL DEFAULT 'ufscar',
                emphasis TEXT NOT NULL DEFAULT 'Materiais Avançados e Nanotecnologia',
                current_period INTEGER NOT NULL DEFAULT 1,
                weekly_study_goal INTEGER NOT NULL DEFAULT 20,
                preferred_slots_json TEXT NOT NULL DEFAULT '["manha","tarde","noite"]',
                google_client_id TEXT NOT NULL DEFAULT '',
                google_sub TEXT,
                avatar_url TEXT NOT NULL DEFAULT '',
                auth_provider TEXT NOT NULL DEFAULT 'local',
                google_connected INTEGER NOT NULL DEFAULT 0,
                google_calendar_scope INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS oauth_states (
                state TEXT PRIMARY KEY,
                code_verifier TEXT NOT NULL,
                user_id INTEGER,
                redirect_after TEXT NOT NULL,
                include_calendar INTEGER NOT NULL DEFAULT 1,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS google_tokens (
                user_id INTEGER PRIMARY KEY,
                access_token_enc TEXT NOT NULL,
                refresh_token_enc TEXT NOT NULL,
                scope TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_progress (
                user_id INTEGER NOT NULL,
                university_id TEXT NOT NULL,
                subject_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                grade REAL,
                checked_topics_json TEXT NOT NULL DEFAULT '[]',
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_id, university_id, subject_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                university_id TEXT NOT NULL,
                subject_id TEXT,
                title TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'class',
                day_of_week INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT '',
                professor TEXT NOT NULL DEFAULT '',
                color TEXT NOT NULL DEFAULT '#38bdf8',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS custom_subjects (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                university_id TEXT NOT NULL,
                code TEXT NOT NULL,
                name TEXT NOT NULL,
                period INTEGER NOT NULL,
                credits INTEGER NOT NULL DEFAULT 4,
                hours INTEGER NOT NULL DEFAULT 60,
                axis TEXT NOT NULL DEFAULT 'materiais_optica',
                prereqs_json TEXT NOT NULL DEFAULT '[]',
                summary TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                university_id TEXT NOT NULL,
                subject_id TEXT,
                subject_name TEXT NOT NULL DEFAULT '',
                subject_code TEXT NOT NULL DEFAULT '',
                category_id TEXT NOT NULL DEFAULT '',
                task_id TEXT NOT NULL DEFAULT '',
                duration_minutes INTEGER NOT NULL,
                mode TEXT NOT NULL DEFAULT 'pomodoro',
                cycles INTEGER NOT NULL DEFAULT 1,
                notes TEXT NOT NULL DEFAULT '',
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS focus_tracker_data (
                user_id INTEGER NOT NULL,
                university_id TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_id, university_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        _ensure_user_columns(conn)
        for col_sql in (
            "ALTER TABLE study_sessions ADD COLUMN category_id TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE study_sessions ADD COLUMN task_id TEXT NOT NULL DEFAULT ''",
        ):
            try:
                conn.execute(col_sql)
            except sqlite3.OperationalError:
                pass
        seed_demo_user(conn)


def load_universities_by_id() -> dict:
    univ_file = WEB_DIR / "data" / "universities.json"
    if not univ_file.exists():
        return {}
    data = json.loads(univ_file.read_text(encoding="utf-8"))
    return {u["id"]: u for u in data.get("universities", [])}


def seed_demo_user(conn: sqlite3.Connection):
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,)).fetchone()
    if existing:
        return

    now = dt.datetime.now(dt.timezone.utc).isoformat()
    pw_hash, salt = hash_password(DEMO_PASSWORD)
    cur = conn.execute(
        """
        INSERT INTO users (name, email, password_hash, salt, university_id, emphasis, current_period, weekly_study_goal, preferred_slots_json, google_client_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Ana Clara Santos",
            DEMO_EMAIL,
            pw_hash,
            salt,
            "ufscar",
            "Materiais Avançados e Nanotecnologia",
            5,
            22,
            json.dumps(["tarde", "noite", "sabado"]),
            "",
            now,
        ),
    )
    user_id = cur.lastrowid

    univs = load_universities_by_id()
    ufscar = univs.get("ufscar")
    if ufscar:
        for subj in ufscar["subjects"]:
            p = subj["period"]
            if p <= 4:
                conn.execute(
                    """
                    INSERT INTO user_progress (user_id, university_id, subject_id, status, grade, checked_topics_json, notes, updated_at)
                    VALUES (?, 'ufscar', ?, 'completed', ?, '[]', '', ?)
                    """,
                    (user_id, subj["id"], round(7.5 + (hash(subj["id"]) % 22) / 10.0, 1), now),
                )
            elif p == 5 and subj["id"] in ("fmat", "fmod", "circ", "ftrans"):
                conn.execute(
                    """
                    INSERT INTO user_progress (user_id, university_id, subject_id, status, grade, checked_topics_json, notes, updated_at)
                    VALUES (?, 'ufscar', ?, 'in_progress', NULL, ?, ?, ?)
                    """,
                    (
                        user_id,
                        subj["id"],
                        json.dumps([0, 1]),
                        "Foco na P1: revisar listas semanais.",
                        now,
                    ),
                )

    demo_schedule = [
        ("fmat", "Física Matemática", "class", 1, "08:00", "10:00", "AT-7 · Sala 112", "Prof. Ricardo Lima", "#818cf8"),
        ("fmat", "Física Matemática", "class", 3, "08:00", "10:00", "AT-7 · Sala 112", "Prof. Ricardo Lima", "#818cf8"),
        ("fmod", "Física Moderna", "class", 2, "10:00", "12:00", "DF · Anfiteatro B", "Profa. Helena Costa", "#a855f7"),
        ("fmod", "Física Moderna", "class", 4, "10:00", "12:00", "DF · Anfiteatro B", "Profa. Helena Costa", "#a855f7"),
        ("circ", "Circuitos Elétricos", "class", 1, "14:00", "16:00", "AT-4 · Lab 03", "Prof. Marcos Souza", "#f59e0b"),
        ("circ", "Circuitos Elétricos", "class", 3, "14:00", "16:00", "AT-4 · Lab 03", "Prof. Marcos Souza", "#f59e0b"),
        ("ftrans", "Fenômenos de Transporte e Fluidos", "class", 2, "14:00", "16:00", "AT-5 · Sala 204", "Prof. Paulo Mendes", "#ec4899"),
        ("ftrans", "Fenômenos de Transporte e Fluidos", "class", 5, "10:00", "12:00", "AT-5 · Sala 204", "Prof. Paulo Mendes", "#ec4899"),
        ("fmat", "Estudo: Física Matemática (Listas & Resíduos)", "study", 2, "16:30", "18:30", "BCo · Piso 3", "", "#818cf8"),
        ("fmod", "Estudo: Física Moderna (Schrödinger 1D)", "study", 3, "16:30", "18:00", "Casa / Mesa", "", "#a855f7"),
        ("circ", "Estudo: Circuitos (Thévenin & Fasores)", "study", 4, "14:30", "16:00", "Sala de Estudos DF", "", "#f59e0b"),
    ]
    for item in demo_schedule:
        conn.execute(
            """
            INSERT INTO user_schedule (user_id, university_id, subject_id, title, kind, day_of_week, start_time, end_time, location, professor, color)
            VALUES (?, 'ufscar', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, *item),
        )

    now_dt = dt.datetime.now(dt.timezone.utc)
    demo_sessions = [
        ("fmat", "Física Matemática", "FIS-501", 50, "pomodoro", 2, "Teorema dos Resíduos e séries de Laurent", (now_dt - dt.timedelta(hours=3)).isoformat(), (now_dt - dt.timedelta(hours=2, minutes=10)).isoformat()),
        ("fmod", "Física Moderna", "FIS-502", 25, "pomodoro", 1, "Poço quadrado infinito e tunelamento", (now_dt - dt.timedelta(days=1, hours=2)).isoformat(), (now_dt - dt.timedelta(days=1, hours=1, minutes=35)).isoformat()),
        ("circ", "Circuitos Elétricos", "ENG-503", 25, "pomodoro", 1, "Análise nodal e equivalentes de Thévenin", (now_dt - dt.timedelta(days=2, hours=4)).isoformat(), (now_dt - dt.timedelta(days=2, hours=3, minutes=35)).isoformat()),
    ]
    for sess in demo_sessions:
        conn.execute(
            """
            INSERT INTO study_sessions (user_id, university_id, subject_id, subject_name, subject_code, duration_minutes, mode, cycles, notes, started_at, ended_at)
            VALUES (?, 'ufscar', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, *sess),
        )


def serialize_user(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "university_id": row["university_id"],
        "emphasis": row["emphasis"],
        "current_period": row["current_period"],
        "weekly_study_goal": row["weekly_study_goal"],
        "preferred_slots": json.loads(row["preferred_slots_json"] or "[]"),
        "google_client_id": row["google_client_id"] or "",
        "avatar_url": row["avatar_url"] or "",
        "auth_provider": row["auth_provider"] or "local",
        "google_connected": bool(row["google_connected"]),
        "google_calendar_scope": bool(row["google_calendar_scope"]),
        "created_at": row["created_at"],
    }


def load_user_state(conn: sqlite3.Connection, user_id: int, university_id: str) -> dict:
    prog_rows = conn.execute(
        """
        SELECT subject_id, status, grade, checked_topics_json, notes, updated_at
        FROM user_progress
        WHERE user_id = ? AND university_id = ?
        """,
        (user_id, university_id),
    ).fetchall()
    progress = {}
    for r in prog_rows:
        progress[r["subject_id"]] = {
            "status": r["status"],
            "grade": r["grade"],
            "checkedTopics": json.loads(r["checked_topics_json"] or "[]"),
            "notes": r["notes"] or "",
            "updatedAt": r["updated_at"],
        }

    sched_rows = conn.execute(
        """
        SELECT id, university_id, subject_id, title, kind, day_of_week, start_time, end_time, location, professor, color
        FROM user_schedule
        WHERE user_id = ? AND university_id = ?
        ORDER BY day_of_week, start_time
        """,
        (user_id, university_id),
    ).fetchall()
    schedule = [
        {
            "id": r["id"],
            "universityId": r["university_id"],
            "subjectId": r["subject_id"],
            "title": r["title"],
            "kind": r["kind"],
            "dayOfWeek": r["day_of_week"],
            "startTime": r["start_time"],
            "endTime": r["end_time"],
            "location": r["location"],
            "professor": r["professor"],
            "color": r["color"],
        }
        for r in sched_rows
    ]

    cust_rows = conn.execute(
        """
        SELECT id, university_id, code, name, period, credits, hours, axis, prereqs_json, summary
        FROM custom_subjects
        WHERE user_id = ? AND university_id = ?
        ORDER BY period, code
        """,
        (user_id, university_id),
    ).fetchall()
    custom_subjects = [
        {
            "id": r["id"],
            "universityId": r["university_id"],
            "code": r["code"],
            "name": r["name"],
            "period": r["period"],
            "credits": r["credits"],
            "hours": r["hours"],
            "axis": r["axis"],
            "type": "Optativa Personalizada",
            "prereqs": json.loads(r["prereqs_json"] or "[]"),
            "customSummary": r["summary"],
            "isCustom": True,
        }
        for r in cust_rows
    ]

    sess_rows = conn.execute(
        """
        SELECT id, university_id, subject_id, subject_name, subject_code, category_id, task_id, duration_minutes, mode, cycles, notes, started_at, ended_at
        FROM study_sessions
        WHERE user_id = ? AND university_id = ?
        ORDER BY ended_at DESC, id DESC
        """,
        (user_id, university_id),
    ).fetchall()
    study_sessions = [
        {
            "id": r["id"],
            "universityId": r["university_id"],
            "subjectId": r["subject_id"],
            "subjectName": r["subject_name"],
            "subjectCode": r["subject_code"],
            "categoryId": r["category_id"] or "",
            "taskId": r["task_id"] or "",
            "durationMinutes": r["duration_minutes"],
            "mode": r["mode"],
            "cycles": r["cycles"],
            "notes": r["notes"],
            "startedAt": r["started_at"],
            "endedAt": r["ended_at"],
        }
        for r in sess_rows
    ]

    ft_row = conn.execute(
        "SELECT payload_json FROM focus_tracker_data WHERE user_id = ? AND university_id = ?",
        (user_id, university_id),
    ).fetchone()
    focus_tracker = None
    if ft_row and ft_row["payload_json"]:
        try:
            focus_tracker = json.loads(ft_row["payload_json"])
        except Exception:
            focus_tracker = None

    return {
        "universityId": university_id,
        "progress": progress,
        "schedule": schedule,
        "customSubjects": custom_subjects,
        "studySessions": study_sessions,
        "focusTracker": focus_tracker,
    }


def load_google_oauth_config() -> dict:
    cfg_file = get_data_dir() / "oauth_config.json"
    file_cfg = {}
    if cfg_file.exists():
        try:
            file_cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        except Exception:
            file_cfg = {}
    client_id = (os.environ.get("GOOGLE_CLIENT_ID") or file_cfg.get("client_id") or "").strip()
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    if not client_secret:
        enc_secret = (file_cfg.get("client_secret_enc") or "").strip()
        if enc_secret:
            try:
                client_secret = decrypt_secret(enc_secret).strip()
            except Exception:
                client_secret = ""
        elif file_cfg.get("client_secret"):
            client_secret = str(file_cfg.get("client_secret") or "").strip()
    redirect_uri = (os.environ.get("GOOGLE_REDIRECT_URI") or file_cfg.get("redirect_uri") or "").strip()
    return {
        "configured": bool(client_id and client_secret),
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
    }


def save_google_oauth_config(client_id: str, client_secret: str, redirect_uri: str = ""):
    cfg_file = get_data_dir() / "oauth_config.json"
    clean_secret = client_secret.strip()
    payload = {
        "client_id": client_id.strip(),
        "client_secret_enc": encrypt_secret(clean_secret) if clean_secret else "",
        "redirect_uri": redirect_uri.strip(),
    }
    cfg_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    try:
        os.chmod(cfg_file, 0o600)
    except OSError:
        pass


# Injectable HTTP helpers for Google OAuth / Calendar API (easily mocked in tests)
def _google_http_post(url: str, data_dict: dict | None = None, json_body: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
    req_headers = dict(headers or {})
    if json_body is not None:
        raw = json.dumps(json_body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    else:
        raw = urllib.parse.urlencode(data_dict or {}).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=raw, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode("utf-8")
            return resp.status, (json.loads(text) if text else {})
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8")
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {"error": text}
        return e.code, parsed


def _google_http_get(url: str, headers: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(url, headers=dict(headers or {}), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode("utf-8")
            return resp.status, (json.loads(text) if text else {})
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8")
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {"error": text}
        return e.code, parsed


def _google_http_patch(url: str, json_body: dict, headers: dict | None = None) -> tuple[int, dict]:
    req_headers = {"Content-Type": "application/json", **dict(headers or {})}
    req = urllib.request.Request(url, data=json.dumps(json_body).encode("utf-8"), headers=req_headers, method="PATCH")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode("utf-8")
            return resp.status, (json.loads(text) if text else {})
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8")
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = {"error": text}
        return e.code, parsed


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _get_valid_google_access_token(conn: sqlite3.Connection, user_id: int) -> tuple[str, str]:
    row = conn.execute("SELECT * FROM google_tokens WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        raise ValueError("Conta Google não conectada. Faça login ou vincule sua conta Google.")
    access_token = decrypt_secret(row["access_token_enc"])
    refresh_token = decrypt_secret(row["refresh_token_enc"])
    expires_at = dt.datetime.fromisoformat(row["expires_at"])
    now = dt.datetime.now(dt.timezone.utc)

    if expires_at > now + dt.timedelta(seconds=60):
        return access_token, row["scope"]

    if not refresh_token:
        raise ValueError("Sessão do Google expirou e não há refresh token. Reconecte sua conta Google.")

    cfg = load_google_oauth_config()
    if not cfg["configured"]:
        raise ValueError("Configuração Google OAuth ausente no servidor.")

    status, resp = _google_http_post(
        GOOGLE_TOKEN_URL,
        data_dict={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
    )
    if status != 200 or not resp.get("access_token"):
        raise ValueError("Não foi possível renovar o token do Google. Reconecte sua conta.")

    new_access = resp["access_token"]
    new_expires = (now + dt.timedelta(seconds=int(resp.get("expires_in", 3600)))).isoformat()
    new_scope = resp.get("scope") or row["scope"]
    conn.execute(
        """
        UPDATE google_tokens
        SET access_token_enc = ?, scope = ?, expires_at = ?, updated_at = ?
        WHERE user_id = ?
        """,
        (encrypt_secret(new_access), new_scope, new_expires, now.isoformat(), user_id),
    )
    return new_access, new_scope


def _next_date_for_weekday(day_of_week: int, base_date: dt.date) -> dt.date:
    iso_base = base_date.isoweekday()  # 1..7
    diff = (int(day_of_week) - iso_base + 7) % 7
    return base_date + dt.timedelta(days=diff)


def _ics_escape(text: str) -> str:
    return (
        (text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _fold_ics_line(line: str) -> str:
    if len(line) <= 72:
        return line
    parts = [line[:72]]
    rest = line[72:]
    while rest:
        parts.append(" " + rest[:71])
        rest = rest[71:]
    return "\r\n".join(parts)


def generate_ics(schedule_rows: list[dict], university_name: str, semester_start: str, weeks: int, include: str) -> str:
    try:
        base_date = dt.date.fromisoformat(semester_start)
    except ValueError:
        base_date = dt.date.today()

    monday = base_date - dt.timedelta(days=base_date.weekday())
    now_stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    weeks = max(1, min(32, int(weeks)))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//EngFisica Brasil//Grade e Horarios//PT-BR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:Engenharia Física — {_ics_escape(university_name)}",
        "X-WR-TIMEZONE:America/Sao_Paulo",
        "BEGIN:VTIMEZONE",
        "TZID:America/Sao_Paulo",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:-0300",
        "TZOFFSETTO:-0300",
        "TZNAME:BRT",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]

    for row in schedule_rows:
        kind = row["kind"]
        if include == "class" and kind != "class":
            continue
        if include == "study" and kind != "study":
            continue

        day_offset = max(0, min(6, int(row["day_of_week"]) - 1))
        event_date = monday + dt.timedelta(days=day_offset)
        sh, sm = [int(x) for x in row["start_time"].split(":")]
        eh, em = [int(x) for x in row["end_time"].split(":")]
        dt_start = dt.datetime.combine(event_date, dt.time(sh, sm))
        dt_end = dt.datetime.combine(event_date, dt.time(eh, em))
        if dt_end <= dt_start:
            dt_end = dt_start + dt.timedelta(hours=1)

        prefix = "[Aula]" if kind == "class" else "[Estudo]"
        summary = f"{prefix} {row['title']}"
        desc_parts = [f"Curso: Engenharia Física ({university_name})"]
        if row.get("professor"):
            desc_parts.append(f"Docente: {row['professor']}")
        if row.get("subject_id"):
            desc_parts.append(f"Disciplina ID: {row['subject_id']}")
        desc_parts.append("Gerado por EngFísica Brasil")
        description = "\n".join(desc_parts)

        uid = f"engfis-{row['id']}-{row['day_of_week']}-{sh:02d}{sm:02d}@engfisica.br"

        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;TZID=America/Sao_Paulo:{dt_start.strftime('%Y%m%dT%H%M%S')}",
                f"DTEND;TZID=America/Sao_Paulo:{dt_end.strftime('%Y%m%dT%H%M%S')}",
                f"RRULE:FREQ=WEEKLY;COUNT={weeks}",
                f"SUMMARY:{_ics_escape(summary)}",
                f"LOCATION:{_ics_escape(row.get('location') or 'Campus / Estudo')}",
                f"DESCRIPTION:{_ics_escape(description)}",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold_ics_line(line) for line in lines) + "\r\n"


class EngFisicaHandler(BaseHTTPRequestHandler):
    server_version = "EngFisicaBrasil/2.0"

    def log_message(self, format, *args):
        if os.environ.get("ENGFISICA_QUIET") != "1":
            super().log_message(format, *args)

    def _is_https(self) -> bool:
        return self.headers.get("X-Forwarded-Proto", "").lower() == "https"

    def _base_origin(self) -> str:
        proto = "https" if self._is_https() else "http"
        host = self.headers.get("Host") or "127.0.0.1:8765"
        return f"{proto}://{host}"

    def _redirect_uri(self, cfg: dict) -> str:
        if cfg.get("redirect_uri"):
            return cfg["redirect_uri"]
        return f"{self._base_origin()}/api/auth/google/callback"

    def _is_localhost_client(self) -> bool:
        ip = (self.client_address[0] or "").strip()
        return ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def _send_security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' https://accounts.google.com; "
            "frame-src https://accounts.google.com; "
            "worker-src 'self'; "
            "manifest-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https://*.googleusercontent.com https://lh3.googleusercontent.com; "
            "connect-src 'self' https://accounts.google.com https://www.googleapis.com https://oauth2.googleapis.com https://openidconnect.googleapis.com; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )

    def _parse_cookies(self) -> dict[str, str]:
        raw = self.headers.get("Cookie", "")
        if not raw:
            return {}
        c = SimpleCookie()
        try:
            c.load(raw)
        except Exception:
            return {}
        return {k: v.value for k, v in c.items()}

    def _append_session_cookies(self, raw_token: str, csrf_token: str):
        secure_flag = "; Secure" if self._is_https() else ""
        self.send_header(
            "Set-Cookie",
            f"{SID_COOKIE}={raw_token}; HttpOnly; SameSite=Lax; Path=/; Max-Age={SESSION_TTL_SECONDS}{secure_flag}",
        )
        self.send_header(
            "Set-Cookie",
            f"{CSRF_COOKIE}={csrf_token}; SameSite=Lax; Path=/; Max-Age={SESSION_TTL_SECONDS}{secure_flag}",
        )

    def _append_clear_cookies(self):
        self.send_header("Set-Cookie", f"{SID_COOKIE}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0")
        self.send_header("Set-Cookie", f"{CSRF_COOKIE}=; SameSite=Lax; Path=/; Max-Age=0")

    def _send_json(self, status: int, payload: dict, cookies: tuple[str, str] | None = None, clear_cookies: bool = False):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if cookies:
            self._append_session_cookies(*cookies)
        if clear_cookies:
            self._append_clear_cookies()
        self.end_headers()
        self.wfile.write(body)

    def _send_redirect(self, location: str, cookies: tuple[str, str] | None = None, clear_cookies: bool = False):
        self.send_response(HTTPStatus.FOUND)
        self._send_security_headers()
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        if cookies:
            self._append_session_cookies(*cookies)
        if clear_cookies:
            self._append_clear_cookies()
        self.end_headers()

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 2_000_000))
        return json.loads(raw.decode("utf-8"))

    def _extract_auth_token(self) -> tuple[str, str]:
        """Returns (token, source) where source is 'bearer', 'cookie', 'query', or ''."""
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            tok = auth[7:].strip()
            if tok:
                return tok, "bearer"
        cookies = self._parse_cookies()
        if cookies.get(SID_COOKIE):
            return cookies[SID_COOKIE], "cookie"
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        qtok = (qs.get("token") or [""])[0]
        if qtok:
            return qtok, "query"
        return "", ""

    def _get_auth_user(self, conn: sqlite3.Connection) -> tuple[sqlite3.Row | None, str, str]:
        raw_token, source = self._extract_auth_token()
        if not raw_token:
            return None, "", ""
        token_hash = hash_session_token(raw_token)
        row = conn.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE (s.token = ? OR s.token = ?) AND s.expires_at > ?
            """,
            (token_hash, raw_token, dt.datetime.now(dt.timezone.utc).isoformat()),
        ).fetchone()
        return row, token_hash, source

    def _verify_csrf_if_cookie(self, auth_source: str) -> bool:
        if auth_source != "cookie":
            return True
        cookies = self._parse_cookies()
        cookie_csrf = cookies.get(CSRF_COOKIE, "")
        header_csrf = self.headers.get("X-CSRF-Token", "")
        return bool(cookie_csrf and header_csrf and hmac.compare_digest(cookie_csrf, header_csrf))

    def _create_session(self, conn: sqlite3.Connection, user_id: int) -> tuple[str, str]:
        raw_token = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(24)
        token_hash = hash_session_token(raw_token)
        expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=SESSION_TTL_SECONDS)).isoformat()
        conn.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)", (token_hash, user_id, expires))
        return raw_token, csrf_token

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            return self._send_json(HTTPStatus.OK, {"ok": True, "service": "engfisica-brasil"})

        if path == "/api/update":
            try:
                return self._send_json(HTTPStatus.OK, {"current": current_version(), "update": check_update(current_version())})
            except Exception:
                return self._send_json(HTTPStatus.OK, {"current": current_version(), "update": None, "offline": True})

        if path == "/api/auth/google/status":
            cfg = load_google_oauth_config()
            cid = cfg["client_id"]
            hint = f"{cid[:12]}…{cid[-18:]}" if len(cid) > 32 else cid
            return self._send_json(
                HTTPStatus.OK,
                {
                    "configured": cfg["configured"],
                    "serverConfigured": cfg["configured"],
                    "redirectUri": self._redirect_uri(cfg),
                    "clientIdHint": hint,
                    "scopes": ["openid", "email", "profile", GOOGLE_CALENDAR_SCOPE],
                    "securityFeatures": [
                        "OAuth 2.0 + PKCE (S256)",
                        "Sessão HttpOnly + SameSite=Lax + CSRF",
                        "Tokens criptografados no servidor",
                        "Revogação em 1 clique",
                    ],
                },
            )

        if path == "/api/auth/google/start":
            cfg = load_google_oauth_config()
            if not cfg["configured"]:
                return self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"error": "Google OAuth não configurado neste servidor."},
                )
            qs = urllib.parse.parse_qs(parsed.query)
            include_calendar = 0 if (qs.get("calendar") or ["1"])[0] == "0" else 1
            mode = (qs.get("mode") or ["login"])[0]
            next_page = (qs.get("next") or ["dashboard"])[0]
            if next_page not in ("dashboard", "grade", "diagrama", "horarios", "universidades", "perfil"):
                next_page = "dashboard"

            link_user_id = None
            if mode == "link":
                with get_conn() as conn:
                    u, _, _ = self._get_auth_user(conn)
                    if u:
                        link_user_id = u["id"]

            state = secrets.token_urlsafe(32)
            code_verifier = secrets.token_urlsafe(64)
            code_challenge = _pkce_challenge(code_verifier)
            expires = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10)).isoformat()

            with get_conn() as conn:
                conn.execute("DELETE FROM oauth_states WHERE expires_at <= ?", (dt.datetime.now(dt.timezone.utc).isoformat(),))
                conn.execute(
                    """
                    INSERT INTO oauth_states (state, code_verifier, user_id, redirect_after, include_calendar, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (state, code_verifier, link_user_id, next_page, include_calendar, expires),
                )

            scopes = ["openid", "email", "profile"]
            if include_calendar:
                scopes.append(GOOGLE_CALENDAR_SCOPE)

            params = {
                "client_id": cfg["client_id"],
                "redirect_uri": self._redirect_uri(cfg),
                "response_type": "code",
                "scope": " ".join(scopes),
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
                "access_type": "offline",
                "include_granted_scopes": "true",
                "prompt": "consent select_account",
            }
            return self._send_redirect(f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}")

        if path == "/api/auth/google/callback":
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("error"):
                err = urllib.parse.quote((qs["error"] or ["access_denied"])[0])
                return self._send_redirect(f"/?oauth_error={err}#login")

            code = (qs.get("code") or [""])[0]
            state = (qs.get("state") or [""])[0]
            if not code or not state:
                return self._send_redirect("/?oauth_error=missing_code_or_state#login")

            now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
            with get_conn() as conn:
                state_row = conn.execute(
                    "SELECT * FROM oauth_states WHERE state = ? AND expires_at > ?",
                    (state, now_iso),
                ).fetchone()
                if not state_row:
                    return self._send_redirect("/?oauth_error=invalid_or_expired_state#login")
                conn.execute("DELETE FROM oauth_states WHERE state = ?", (state,))

            cfg = load_google_oauth_config()
            if not cfg["configured"]:
                return self._send_redirect("/?oauth_error=oauth_not_configured#login")

            t_status, t_data = _google_http_post(
                GOOGLE_TOKEN_URL,
                data_dict={
                    "code": code,
                    "client_id": cfg["client_id"],
                    "client_secret": cfg["client_secret"],
                    "redirect_uri": self._redirect_uri(cfg),
                    "grant_type": "authorization_code",
                    "code_verifier": state_row["code_verifier"],
                },
            )
            access_token = t_data.get("access_token")
            if t_status != 200 or not access_token:
                return self._send_redirect("/?oauth_error=token_exchange_failed#login")

            u_status, u_data = _google_http_get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            google_sub = u_data.get("sub")
            email = (u_data.get("email") or "").strip().lower()
            email_verified = bool(u_data.get("email_verified"))
            if u_status != 200 or not google_sub or not email or not email_verified:
                return self._send_redirect("/?oauth_error=unverified_google_account#login")

            display_name = (u_data.get("name") or email.split("@")[0]).strip()
            avatar_url = (u_data.get("picture") or "").strip()
            granted_scope = t_data.get("scope") or ("openid email profile " + (GOOGLE_CALENDAR_SCOPE if state_row["include_calendar"] else ""))
            has_cal_scope = 1 if (GOOGLE_CALENDAR_SCOPE in granted_scope or state_row["include_calendar"]) else 0
            refresh_token = t_data.get("refresh_token") or ""
            expires_at = (
                dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=int(t_data.get("expires_in", 3600)))
            ).isoformat()

            with get_conn() as conn:
                user_row = None
                if state_row["user_id"]:
                    user_row = conn.execute("SELECT * FROM users WHERE id = ?", (state_row["user_id"],)).fetchone()
                if not user_row:
                    user_row = conn.execute("SELECT * FROM users WHERE google_sub = ?", (google_sub,)).fetchone()
                if not user_row:
                    user_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

                if user_row:
                    user_id = user_row["id"]
                    new_provider = "google" if user_row["auth_provider"] == "google" else user_row["auth_provider"]
                    conn.execute(
                        """
                        UPDATE users
                        SET google_sub = ?, avatar_url = ?, auth_provider = ?, google_connected = 1, google_calendar_scope = ?
                        WHERE id = ?
                        """,
                        (google_sub, avatar_url or user_row["avatar_url"], new_provider, max(user_row["google_calendar_scope"], has_cal_scope), user_id),
                    )
                else:
                    pw_hash, salt = hash_password(secrets.token_urlsafe(32))
                    cur = conn.execute(
                        """
                        INSERT INTO users (name, email, password_hash, salt, university_id, emphasis, current_period, google_sub, avatar_url, auth_provider, google_connected, google_calendar_scope, created_at)
                        VALUES (?, ?, ?, ?, 'ufscar', 'Geral', 1, ?, ?, 'google', 1, ?, ?)
                        """,
                        (display_name, email, pw_hash, salt, google_sub, avatar_url, has_cal_scope, now_iso),
                    )
                    user_id = cur.lastrowid

                existing_tok = conn.execute("SELECT refresh_token_enc FROM google_tokens WHERE user_id = ?", (user_id,)).fetchone()
                refresh_enc = encrypt_secret(refresh_token) if refresh_token else (existing_tok["refresh_token_enc"] if existing_tok else "")
                conn.execute(
                    """
                    INSERT INTO google_tokens (user_id, access_token_enc, refresh_token_enc, scope, expires_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET
                        access_token_enc = excluded.access_token_enc,
                        refresh_token_enc = excluded.refresh_token_enc,
                        scope = excluded.scope,
                        expires_at = excluded.expires_at,
                        updated_at = excluded.updated_at
                    """,
                    (user_id, encrypt_secret(access_token), refresh_enc, granted_scope, expires_at, now_iso),
                )

                raw_token, csrf_token = self._create_session(conn, user_id)

            next_page = state_row["redirect_after"] or "dashboard"
            return self._send_redirect(f"/?google_linked=1#{next_page}", cookies=(raw_token, csrf_token))

        if path == "/api/auth/me":
            with get_conn() as conn:
                user, _, _ = self._get_auth_user(conn)
                if not user:
                    return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
                return self._send_json(HTTPStatus.OK, {"user": serialize_user(user)})

        if path == "/api/state":
            qs = urllib.parse.parse_qs(parsed.query)
            with get_conn() as conn:
                user, _, _ = self._get_auth_user(conn)
                if not user:
                    return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
                univ_id = (qs.get("university_id") or [user["university_id"]])[0]
                state = load_user_state(conn, user["id"], univ_id)
                return self._send_json(HTTPStatus.OK, state)

        if path == "/api/calendar/export.ics":
            qs = urllib.parse.parse_qs(parsed.query)
            with get_conn() as conn:
                user, _, _ = self._get_auth_user(conn)
                if not user:
                    return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
                univ_id = (qs.get("university_id") or [user["university_id"]])[0]
                semester_start = (qs.get("semester_start") or [dt.date.today().isoformat()])[0]
                weeks = int((qs.get("weeks") or ["16"])[0])
                include = (qs.get("include") or ["all"])[0]
                state = load_user_state(conn, user["id"], univ_id)
                univ_map = load_universities_by_id()
                univ_name = univ_map.get(univ_id, {}).get("acronym", univ_id.upper())
                ics_text = generate_ics(
                    [
                        {
                            "id": s["id"],
                            "subject_id": s["subjectId"],
                            "title": s["title"],
                            "kind": s["kind"],
                            "day_of_week": s["dayOfWeek"],
                            "start_time": s["startTime"],
                            "end_time": s["endTime"],
                            "location": s["location"],
                            "professor": s["professor"],
                        }
                        for s in state["schedule"]
                    ],
                    univ_name,
                    semester_start,
                    weeks,
                    include,
                )
                body = ics_text.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self._send_security_headers()
                self.send_header("Content-Type", "text/calendar; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="engfisica-{univ_id}.ics"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

        if path.startswith("/api/"):
            return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint não encontrado."})

        return self._serve_static(path)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception:
            return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON inválido."})

        if path == "/api/auth/google/config":
            if not self._is_localhost_client():
                return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Configuração permitida apenas via localhost."})
            cid = (body.get("clientId") or "").strip()
            csec = (body.get("clientSecret") or "").strip()
            ruri = (body.get("redirectUri") or "").strip()
            if not cid or not csec:
                return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Informe o Client ID e o Client Secret do Google."})
            save_google_oauth_config(cid, csec, ruri)
            return self._send_json(HTTPStatus.OK, {"ok": True, "configured": True})

        if path == "/api/auth/register":
            if not check_rate_limit(self.client_address[0], "auth"):
                return self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Muitas tentativas. Aguarde alguns minutos."})
            name = (body.get("name") or "").strip()
            email = (body.get("email") or "").strip().lower()
            password = body.get("password") or ""
            univ_id = (body.get("university_id") or "ufscar").strip()
            emphasis = (body.get("emphasis") or "Geral").strip()
            current_period = max(1, min(10, int(body.get("current_period") or 1)))
            if not name or "@" not in email or len(password) < 8:
                return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Informe nome, e-mail válido e senha com ao menos 8 caracteres."})

            with get_conn() as conn:
                if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
                    return self._send_json(HTTPStatus.CONFLICT, {"error": "Já existe uma conta cadastrada com este e-mail."})
                pw_hash, salt = hash_password(password)
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                cur = conn.execute(
                    """
                    INSERT INTO users (name, email, password_hash, salt, university_id, emphasis, current_period, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (name, email, pw_hash, salt, univ_id, emphasis, current_period, now),
                )
                user_id = cur.lastrowid
                raw_token, csrf_token = self._create_session(conn, user_id)
                user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
                return self._send_json(
                    HTTPStatus.CREATED,
                    {"token": raw_token, "user": serialize_user(user_row)},
                    cookies=(raw_token, csrf_token),
                )

        if path == "/api/auth/login":
            if not check_rate_limit(self.client_address[0], "auth"):
                return self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "Muitas tentativas de login. Aguarde alguns minutos."})
            email = (body.get("email") or "").strip().lower()
            password = body.get("password") or ""
            with get_conn() as conn:
                user_row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                if not user_row or not verify_password(password, user_row["password_hash"], user_row["salt"]):
                    return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "E-mail ou senha incorretos."})
                raw_token, csrf_token = self._create_session(conn, user_row["id"])
                return self._send_json(
                    HTTPStatus.OK,
                    {"token": raw_token, "user": serialize_user(user_row)},
                    cookies=(raw_token, csrf_token),
                )

        if path == "/api/auth/logout":
            with get_conn() as conn:
                user, token_hash, source = self._get_auth_user(conn)
                if user and not self._verify_csrf_if_cookie(source):
                    return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Token CSRF inválido."})
                if token_hash:
                    conn.execute("DELETE FROM sessions WHERE token = ?", (token_hash,))
            return self._send_json(HTTPStatus.OK, {"ok": True}, clear_cookies=True)

        with get_conn() as conn:
            user, token_hash, source = self._get_auth_user(conn)
            if not user:
                return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
            if not self._verify_csrf_if_cookie(source):
                return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Token CSRF inválido ou ausente."})

            if path == "/api/auth/logout-all":
                conn.execute("DELETE FROM sessions WHERE user_id = ? AND token != ?", (user["id"], token_hash))
                return self._send_json(HTTPStatus.OK, {"ok": True})

            if path == "/api/auth/google/revoke":
                tok_row = conn.execute("SELECT access_token_enc FROM google_tokens WHERE user_id = ?", (user["id"],)).fetchone()
                if tok_row:
                    try:
                        access_tok = decrypt_secret(tok_row["access_token_enc"])
                        if access_tok:
                            _google_http_post(GOOGLE_REVOKE_URL, data_dict={"token": access_tok})
                    except Exception:
                        pass
                conn.execute("DELETE FROM google_tokens WHERE user_id = ?", (user["id"],))
                conn.execute("UPDATE users SET google_connected = 0, google_calendar_scope = 0 WHERE id = ?", (user["id"],))
                updated = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
                return self._send_json(HTTPStatus.OK, {"ok": True, "user": serialize_user(updated)})

            if path == "/api/calendar/google-sync":
                univ_id = body.get("universityId") or user["university_id"]
                semester_start = body.get("semesterStart") or dt.date.today().isoformat()
                weeks = max(1, min(32, int(body.get("weeks") or 16)))
                try:
                    base_date = dt.date.fromisoformat(semester_start)
                except ValueError:
                    base_date = dt.date.today()

                try:
                    access_token, scope = _get_valid_google_access_token(conn, user["id"])
                except ValueError as err:
                    return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(err)})

                if GOOGLE_CALENDAR_SCOPE not in scope and not user["google_calendar_scope"]:
                    return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Permissão do Google Agenda não concedida. Reconecte autorizando a agenda."})

                state = load_user_state(conn, user["id"], univ_id)
                schedule = state["schedule"]
                univ_map = load_universities_by_id()
                univ_name = univ_map.get(univ_id, {}).get("acronym", univ_id.upper())
                headers = {"Authorization": f"Bearer {access_token}"}

                created_count = 0
                updated_count = 0
                for ev in schedule:
                    ev_date = _next_date_for_weekday(ev["dayOfWeek"], base_date)
                    d_str = ev_date.isoformat()
                    prefix = "[Aula]" if ev["kind"] == "class" else "[Estudo]"
                    ext_uid = f"engfis-{univ_id}-{ev['id']}"
                    payload = {
                        "summary": f"{prefix} {ev['title']}",
                        "location": ev.get("location") or "Campus / Estudo",
                        "description": f"Curso: Engenharia Física ({univ_name})\nSincronizado com segurança pelo EngFísica Brasil",
                        "start": {"dateTime": f"{d_str}T{ev['startTime']}:00-03:00", "timeZone": "America/Sao_Paulo"},
                        "end": {"dateTime": f"{d_str}T{ev['endTime']}:00-03:00", "timeZone": "America/Sao_Paulo"},
                        "recurrence": [f"RRULE:FREQ=WEEKLY;COUNT={weeks}"],
                        "extendedProperties": {"private": {"engfisica_uid": ext_uid}},
                    }

                    search_url = f"{GOOGLE_CALENDAR_EVENTS_URL}?{urllib.parse.urlencode({'privateExtendedProperty': f'engfisica_uid={ext_uid}'})}"
                    l_status, l_data = _google_http_get(search_url, headers=headers)
                    existing_items = l_data.get("items", []) if l_status == 200 else []
                    if existing_items:
                        g_id = existing_items[0]["id"]
                        p_status, p_err = _google_http_patch(f"{GOOGLE_CALENDAR_EVENTS_URL}/{urllib.parse.quote(g_id)}", payload, headers=headers)
                        if p_status not in (200, 201):
                            return self._send_json(HTTPStatus.BAD_GATEWAY, {"error": f"Erro ao atualizar evento no Google: {p_err}"})
                        updated_count += 1
                    else:
                        c_status, c_err = _google_http_post(GOOGLE_CALENDAR_EVENTS_URL, json_body=payload, headers=headers)
                        if c_status not in (200, 201):
                            return self._send_json(HTTPStatus.BAD_GATEWAY, {"error": f"Erro ao criar evento no Google: {c_err}"})
                        created_count += 1

                return self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "synced": created_count + updated_count,
                        "created": created_count,
                        "updated": updated_count,
                        "calendarUrl": "https://calendar.google.com/",
                    },
                )

            if path == "/api/schedule":
                univ_id = body.get("universityId") or user["university_id"]
                title = (body.get("title") or "").strip()
                if not title:
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Título obrigatório."})
                cur = conn.execute(
                    """
                    INSERT INTO user_schedule (user_id, university_id, subject_id, title, kind, day_of_week, start_time, end_time, location, professor, color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        univ_id,
                        body.get("subjectId"),
                        title,
                        body.get("kind", "class"),
                        int(body.get("dayOfWeek", 1)),
                        body.get("startTime", "08:00"),
                        body.get("endTime", "10:00"),
                        body.get("location", ""),
                        body.get("professor", ""),
                        body.get("color", "#38bdf8"),
                    ),
                )
                item_id = cur.lastrowid
                return self._send_json(
                    HTTPStatus.CREATED,
                    {
                        "item": {
                            "id": item_id,
                            "universityId": univ_id,
                            "subjectId": body.get("subjectId"),
                            "title": title,
                            "kind": body.get("kind", "class"),
                            "dayOfWeek": int(body.get("dayOfWeek", 1)),
                            "startTime": body.get("startTime", "08:00"),
                            "endTime": body.get("endTime", "10:00"),
                            "location": body.get("location", ""),
                            "professor": body.get("professor", ""),
                            "color": body.get("color", "#38bdf8"),
                        }
                    },
                )

            if path == "/api/schedule/bulk":
                univ_id = body.get("universityId") or user["university_id"]
                items = body.get("items") or []
                created = []
                for it in items:
                    title = (it.get("title") or "").strip()
                    if not title:
                        continue
                    cur = conn.execute(
                        """
                        INSERT INTO user_schedule (user_id, university_id, subject_id, title, kind, day_of_week, start_time, end_time, location, professor, color)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user["id"],
                            univ_id,
                            it.get("subjectId"),
                            title,
                            it.get("kind", "study"),
                            int(it.get("dayOfWeek", 1)),
                            it.get("startTime", "14:00"),
                            it.get("endTime", "15:30"),
                            it.get("location", ""),
                            it.get("professor", ""),
                            it.get("color", "#38bdf8"),
                        ),
                    )
                    created.append({**it, "id": cur.lastrowid, "universityId": univ_id})
                return self._send_json(HTTPStatus.CREATED, {"items": created})

            if path == "/api/study-sessions":
                univ_id = body.get("universityId") or user["university_id"]
                try:
                    duration_minutes = int(body.get("durationMinutes", 0))
                except (TypeError, ValueError):
                    duration_minutes = 0
                if duration_minutes < 1 or duration_minutes > 720:
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Duração deve ser entre 1 e 720 minutos."})
                subject_id = body.get("subjectId") or None
                subject_name = (body.get("subjectName") or "Estudo Geral").strip()
                subject_code = (body.get("subjectCode") or "").strip()
                category_id = str(body.get("categoryId") or "").strip()[:64]
                task_id = str(body.get("taskId") or "").strip()[:64]
                mode = (body.get("mode") or "pomodoro").strip()
                if mode not in ("pomodoro", "stopwatch", "manual"):
                    mode = "pomodoro"
                cycles = max(1, min(24, int(body.get("cycles") or 1)))
                notes = (body.get("notes") or "").strip()[:400]
                now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
                ended_at = (body.get("endedAt") or now_iso).strip()
                started_at = (body.get("startedAt") or ended_at).strip()
                cur = conn.execute(
                    """
                    INSERT INTO study_sessions (user_id, university_id, subject_id, subject_name, subject_code, category_id, task_id, duration_minutes, mode, cycles, notes, started_at, ended_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (user["id"], univ_id, subject_id, subject_name, subject_code, category_id, task_id, duration_minutes, mode, cycles, notes, started_at, ended_at),
                )
                return self._send_json(
                    HTTPStatus.CREATED,
                    {
                        "session": {
                            "id": cur.lastrowid,
                            "universityId": univ_id,
                            "subjectId": subject_id,
                            "subjectName": subject_name,
                            "subjectCode": subject_code,
                            "categoryId": category_id,
                            "taskId": task_id,
                            "durationMinutes": duration_minutes,
                            "mode": mode,
                            "cycles": cycles,
                            "notes": notes,
                            "startedAt": started_at,
                            "endedAt": ended_at,
                        }
                    },
                )

            if path == "/api/custom-subjects":
                univ_id = body.get("universityId") or user["university_id"]
                name = (body.get("name") or "").strip()
                code = (body.get("code") or "OPT-01").strip()
                if not name:
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Nome da disciplina é obrigatório."})
                sid = f"custom_{secrets.token_hex(4)}"
                period = max(1, min(10, int(body.get("period", 9))))
                credits = max(1, min(20, int(body.get("credits", 4))))
                hours = max(15, min(360, int(body.get("hours", 60))))
                axis = body.get("axis", "materiais_optica")
                prereqs = body.get("prereqs") or []
                summary = body.get("summary") or ""
                conn.execute(
                    """
                    INSERT INTO custom_subjects (id, user_id, university_id, code, name, period, credits, hours, axis, prereqs_json, summary)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (sid, user["id"], univ_id, code, name, period, credits, hours, axis, json.dumps(prereqs), summary),
                )
                return self._send_json(
                    HTTPStatus.CREATED,
                    {
                        "subject": {
                            "id": sid,
                            "universityId": univ_id,
                            "code": code,
                            "name": name,
                            "period": period,
                            "credits": credits,
                            "hours": hours,
                            "axis": axis,
                            "type": "Optativa Personalizada",
                            "prereqs": prereqs,
                            "customSummary": summary,
                            "isCustom": True,
                        }
                    },
                )

        return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint não encontrado."})

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except Exception:
            return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON inválido."})

        with get_conn() as conn:
            user, _, source = self._get_auth_user(conn)
            if not user:
                return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
            if not self._verify_csrf_if_cookie(source):
                return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Token CSRF inválido ou ausente."})

            if path == "/api/progress":
                univ_id = body.get("universityId") or user["university_id"]
                items = body.get("items")
                if items is None:
                    items = [body]
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                completed_ids = []
                for it in items:
                    sid = it.get("subjectId")
                    if not sid:
                        continue
                    existing = conn.execute(
                        "SELECT * FROM user_progress WHERE user_id = ? AND university_id = ? AND subject_id = ?",
                        (user["id"], univ_id, sid),
                    ).fetchone()
                    status = it.get("status", existing["status"] if existing else "pending")
                    if status not in ("completed", "in_progress", "pending"):
                        status = "pending"
                    if status == "completed":
                        completed_ids.append(sid)
                    grade = it["grade"] if "grade" in it else (existing["grade"] if existing else None)
                    checked_topics = it["checkedTopics"] if "checkedTopics" in it else (json.loads(existing["checked_topics_json"]) if existing else [])
                    notes = it["notes"] if "notes" in it else (existing["notes"] if existing else "")
                    conn.execute(
                        """
                        INSERT INTO user_progress (user_id, university_id, subject_id, status, grade, checked_topics_json, notes, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(user_id, university_id, subject_id) DO UPDATE SET
                            status = excluded.status,
                            grade = excluded.grade,
                            checked_topics_json = excluded.checked_topics_json,
                            notes = excluded.notes,
                            updated_at = excluded.updated_at
                        """,
                        (user["id"], univ_id, sid, status, grade, json.dumps(checked_topics), notes, now),
                    )
                removed_count = 0
                if completed_ids:
                    placeholders = ",".join("?" for _ in completed_ids)
                    cur = conn.execute(
                        f"DELETE FROM user_schedule WHERE user_id = ? AND university_id = ? AND subject_id IN ({placeholders})",
                        (user["id"], univ_id, *completed_ids),
                    )
                    removed_count = cur.rowcount
                return self._send_json(HTTPStatus.OK, {"ok": True, "removedScheduleCount": removed_count})

            if path.startswith("/api/schedule/"):
                sid_str = path.split("/api/schedule/", 1)[1]
                if not sid_str.isdigit():
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "ID inválido."})
                item_id = int(sid_str)
                conn.execute(
                    """
                    UPDATE user_schedule
                    SET subject_id = ?, title = ?, kind = ?, day_of_week = ?, start_time = ?, end_time = ?, location = ?, professor = ?, color = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        body.get("subjectId"),
                        body.get("title", ""),
                        body.get("kind", "class"),
                        int(body.get("dayOfWeek", 1)),
                        body.get("startTime", "08:00"),
                        body.get("endTime", "10:00"),
                        body.get("location", ""),
                        body.get("professor", ""),
                        body.get("color", "#38bdf8"),
                        item_id,
                        user["id"],
                    ),
                )
                return self._send_json(HTTPStatus.OK, {"ok": True})

            if path == "/api/focus-tracker":
                univ_id = body.get("universityId") or user["university_id"]
                payload = {
                    "categories": body.get("categories") if isinstance(body.get("categories"), list) else [],
                    "goals": body.get("goals") if isinstance(body.get("goals"), list) else [],
                    "tasks": body.get("tasks") if isinstance(body.get("tasks"), list) else [],
                }
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                conn.execute(
                    """
                    INSERT INTO focus_tracker_data (user_id, university_id, payload_json, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(user_id, university_id) DO UPDATE SET
                        payload_json = excluded.payload_json,
                        updated_at = excluded.updated_at
                    """,
                    (user["id"], univ_id, json.dumps(payload, ensure_ascii=False), now),
                )
                return self._send_json(HTTPStatus.OK, {"ok": True, "focusTracker": payload})

        return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint não encontrado."})

    def do_PATCH(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path != "/api/auth/profile" and not path.startswith("/api/study-sessions/"):
            return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint não encontrado."})
        try:
            body = self._read_json_body()
        except Exception:
            return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON inválido."})

        with get_conn() as conn:
            user, _, source = self._get_auth_user(conn)
            if not user:
                return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
            if not self._verify_csrf_if_cookie(source):
                return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Token CSRF inválido ou ausente."})

            if path.startswith("/api/study-sessions/"):
                sid_str = path.split("/api/study-sessions/", 1)[1]
                if not sid_str.isdigit():
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "ID inválido."})
                sid = int(sid_str)
                existing = conn.execute(
                    "SELECT * FROM study_sessions WHERE id = ? AND user_id = ?",
                    (sid, user["id"]),
                ).fetchone()
                if not existing:
                    return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Sessão não encontrada."})
                try:
                    duration_minutes = int(body.get("durationMinutes", existing["duration_minutes"]))
                except (TypeError, ValueError):
                    duration_minutes = existing["duration_minutes"]
                if duration_minutes < 1 or duration_minutes > 720:
                    return self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Duração deve ser entre 1 e 720 minutos."})
                subject_id = body.get("subjectId") if "subjectId" in body else existing["subject_id"]
                subject_name = (body.get("subjectName") if "subjectName" in body else existing["subject_name"] or "Estudo Geral").strip()
                subject_code = (body.get("subjectCode") if "subjectCode" in body else existing["subject_code"] or "").strip()
                category_id = str(body.get("categoryId") if "categoryId" in body else existing["category_id"] or "").strip()[:64]
                task_id = str(body.get("taskId") if "taskId" in body else existing["task_id"] or "").strip()[:64]
                notes = str(body.get("notes") if "notes" in body else existing["notes"] or "").strip()[:400]
                started_at = str(body.get("startedAt") or existing["started_at"]).strip()
                ended_at = str(body.get("endedAt") or existing["ended_at"]).strip()
                conn.execute(
                    """
                    UPDATE study_sessions
                    SET subject_id = ?, subject_name = ?, subject_code = ?, category_id = ?, task_id = ?,
                        duration_minutes = ?, notes = ?, started_at = ?, ended_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (subject_id, subject_name, subject_code, category_id, task_id, duration_minutes, notes, started_at, ended_at, sid, user["id"]),
                )
                return self._send_json(
                    HTTPStatus.OK,
                    {
                        "session": {
                            "id": sid,
                            "universityId": existing["university_id"],
                            "subjectId": subject_id,
                            "subjectName": subject_name,
                            "subjectCode": subject_code,
                            "categoryId": category_id,
                            "taskId": task_id,
                            "durationMinutes": duration_minutes,
                            "mode": existing["mode"],
                            "cycles": existing["cycles"],
                            "notes": notes,
                            "startedAt": started_at,
                            "endedAt": ended_at,
                        }
                    },
                )

            name = (body.get("name") or user["name"]).strip()
            university_id = (body.get("university_id") or user["university_id"]).strip()
            emphasis = (body.get("emphasis") or user["emphasis"]).strip()
            current_period = max(1, min(10, int(body.get("current_period", user["current_period"]))))
            weekly_study_goal = max(2, min(60, int(body.get("weekly_study_goal", user["weekly_study_goal"]))))
            preferred_slots = body.get("preferred_slots")
            if preferred_slots is None:
                preferred_slots_json = user["preferred_slots_json"]
            else:
                preferred_slots_json = json.dumps(preferred_slots)
            google_client_id = body.get("google_client_id")
            if google_client_id is None:
                google_client_id = user["google_client_id"]

            conn.execute(
                """
                UPDATE users
                SET name = ?, university_id = ?, emphasis = ?, current_period = ?, weekly_study_goal = ?, preferred_slots_json = ?, google_client_id = ?
                WHERE id = ?
                """,
                (name, university_id, emphasis, current_period, weekly_study_goal, preferred_slots_json, google_client_id.strip(), user["id"]),
            )
            updated = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
            return self._send_json(HTTPStatus.OK, {"user": serialize_user(updated)})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        with get_conn() as conn:
            user, _, source = self._get_auth_user(conn)
            if not user:
                return self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Não autenticado."})
            if not self._verify_csrf_if_cookie(source):
                return self._send_json(HTTPStatus.FORBIDDEN, {"error": "Token CSRF inválido ou ausente."})

            if path == "/api/schedule":
                qs = urllib.parse.parse_qs(parsed.query)
                univ_id = (qs.get("university_id") or [user["university_id"]])[0]
                scope = (qs.get("scope") or ["all"])[0]
                if scope == "study":
                    cur = conn.execute(
                        "DELETE FROM user_schedule WHERE user_id = ? AND university_id = ? AND kind = 'study'",
                        (user["id"], univ_id),
                    )
                elif scope == "class":
                    cur = conn.execute(
                        "DELETE FROM user_schedule WHERE user_id = ? AND university_id = ? AND kind = 'class'",
                        (user["id"], univ_id),
                    )
                elif scope == "completed":
                    cur = conn.execute(
                        """
                        DELETE FROM user_schedule
                        WHERE user_id = ? AND university_id = ? AND subject_id IN (
                            SELECT subject_id FROM user_progress
                            WHERE user_id = ? AND university_id = ? AND status = 'completed'
                        )
                        """,
                        (user["id"], univ_id, user["id"], univ_id),
                    )
                elif scope == "non_in_progress":
                    cur = conn.execute(
                        """
                        DELETE FROM user_schedule
                        WHERE user_id = ? AND university_id = ? AND subject_id IS NOT NULL AND subject_id NOT IN (
                            SELECT subject_id FROM user_progress
                            WHERE user_id = ? AND university_id = ? AND status = 'in_progress'
                        )
                        """,
                        (user["id"], univ_id, user["id"], univ_id),
                    )
                else:
                    cur = conn.execute(
                        "DELETE FROM user_schedule WHERE user_id = ? AND university_id = ?",
                        (user["id"], univ_id),
                    )
                return self._send_json(HTTPStatus.OK, {"ok": True, "deleted": cur.rowcount})

            if path.startswith("/api/schedule/"):
                sid_str = path.split("/api/schedule/", 1)[1]
                if sid_str.isdigit():
                    conn.execute("DELETE FROM user_schedule WHERE id = ? AND user_id = ?", (int(sid_str), user["id"]))
                    return self._send_json(HTTPStatus.OK, {"ok": True})

            if path == "/api/study-sessions":
                qs = urllib.parse.parse_qs(parsed.query)
                univ_id = (qs.get("university_id") or [user["university_id"]])[0]
                cur = conn.execute(
                    "DELETE FROM study_sessions WHERE user_id = ? AND university_id = ?",
                    (user["id"], univ_id),
                )
                return self._send_json(HTTPStatus.OK, {"ok": True, "deleted": cur.rowcount})

            if path.startswith("/api/study-sessions/"):
                sid_str = path.split("/api/study-sessions/", 1)[1]
                if sid_str.isdigit():
                    conn.execute("DELETE FROM study_sessions WHERE id = ? AND user_id = ?", (int(sid_str), user["id"]))
                    return self._send_json(HTTPStatus.OK, {"ok": True})

            if path.startswith("/api/custom-subjects/"):
                cid = path.split("/api/custom-subjects/", 1)[1]
                conn.execute("DELETE FROM custom_subjects WHERE id = ? AND user_id = ?", (cid, user["id"]))
                conn.execute("DELETE FROM user_progress WHERE subject_id = ? AND user_id = ?", (cid, user["id"]))
                return self._send_json(HTTPStatus.OK, {"ok": True})

        return self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint não encontrado."})

    def _serve_static(self, url_path: str):
        clean_path = urllib.parse.unquote(url_path.split("?", 1)[0]).lstrip("/")
        if not clean_path:
            clean_path = "index.html"
        target = (WEB_DIR / clean_path).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.exists() or target.is_dir():
            target = WEB_DIR / "index.html"
        if not target.exists():
            return self.send_error(HTTPStatus.NOT_FOUND, "Not found")

        ctype, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif target.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif target.suffix in (".json", ".webmanifest"):
            ctype = "application/json; charset=utf-8"
        elif target.suffix == ".png":
            ctype = "image/png"
        elif target.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        elif ctype is None:
            ctype = "application/octet-stream"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self._send_security_headers()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if target.name == "sw.js":
            self.send_header("Service-Worker-Allowed", "/")
            self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    init_db()
    return ThreadingHTTPServer((host, port), EngFisicaHandler)


def run_server(host: str = "127.0.0.1", port: int = 8765):
    server = create_server(host, port)
    print(f"EngFísica Brasil rodando em http://{host}:{port} (Ctrl+C para sair)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor web EngFísica Brasil")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    args = parser.parse_args()
    run_server(args.host, args.port)
