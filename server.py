#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
REJOIN MANAGER
=================================================================
Tool tu quan ly nhieu tai khoan Roblox dang treo AFK:
  - Bang trang thai (online / roi mang / dang rejoin) theo thoi gian thuc
  - TU DONG REJOIN khi agent phat hien game bi disconnect
  - Giam sat RAM / CPU / GPU tung thiet bi
  - Nhat ky su kien + thong ke

Chi dung thu vien chuan cua Python 3.8+ -> KHONG CAN pip install.
Chay duoc tren: VPS, may tinh, Termux (Android), cloud phone.
Khong mat khau, khong dang nhap, khong tinh nang VIP/Free.

Chay:
    python3 server.py
    Mo trinh duyet:  http://<dia-chi-ip>:8787
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import mimetypes
import os
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import notify as _notify          # thong bao Discord co anh
except Exception as _e:               # pragma: no cover
    _notify = None
    print(f'[canh bao] khong load duoc notify.py: {_e}')

# ============================================================ CAU HINH
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = Path(os.environ.get("REJOIN_DB", str(BASE_DIR / "rejoin.db")))
HOST = os.environ.get("REJOIN_HOST", "0.0.0.0")
PORT = int(os.environ.get("REJOIN_PORT") or os.environ.get("PORT") or "8787")  # PORT = host cloud cap (Render...)
STALE_SECONDS = int(os.environ.get("REJOIN_STALE", "45"))     # qua bao lau coi la roi mang
REJOIN_WINDOW = int(os.environ.get("REJOIN_WINDOW", "180"))   # giu trang thai "dang rejoin"

_LOCK = threading.RLock()

DEFAULT_SETTINGS = {
    "auto_rejoin": "1",           # bat/tat tu dong rejoin toan cuc
    "auto_rejoin_cooldown": "60", # nghi bao lau giua 2 lan rejoin cua cung 1 acc
    "notify_enabled": "0",        # bat/tat thong bao Discord
    "discord_webhook": "",        # URL webhook Discord
    "notify_events": "auto_rejoin,rejoin,offline",  # su kien nao thi bao
    "notify_cooldown": "60",      # nghi bao lau giua 2 lan bao cung 1 su kien
    "notify_hot": "90",           # nguong CPU/RAM/GPU (%) de bao qua tai
}

NUMERIC_SETTINGS = ("auto_rejoin_cooldown", "notify_cooldown", "notify_hot")

# bo nho anh chup man hinh gan nhat cua tung thiet bi
_SCREENSHOTS: dict[str, tuple[float, bytes]] = {}
_NOTIFY_LAST: dict[str, float] = {}
_NOTIFY_LOCK = threading.Lock()
MAX_SCREENSHOT = 8 * 1024 * 1024
# tin thong bao DANG DOI anh man hinh (device -> danh sach tin) + luc da yeu cau agent chup
_PENDING_SHOTS: dict[str, list] = {}
_SHOT_REQ: dict[str, float] = {}
_SHOT_WAIT_MAX = 30.0  # doi anh toi da 30s, qua han gui tin khong anh
# may nao khong chup duoc man hinh (shot_ok=False tu agent bao) -> khong doi nua
_SHOT_SUPPORT: dict[str, tuple[bool, str]] = {}

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    username         TEXT UNIQUE NOT NULL,
    display_name     TEXT    DEFAULT '',
    place_id         TEXT    DEFAULT '',
    job_id           TEXT    DEFAULT '',
    device           TEXT    DEFAULT '',
    note             TEXT    DEFAULT '',
    status           TEXT    DEFAULT 'offline',
    last_seen        REAL    DEFAULT 0,
    rejoin_count     INTEGER DEFAULT 0,
    rejoin_requested REAL    DEFAULT 0,
    rejoin_ack       REAL    DEFAULT 0,
    auto_rejoin      INTEGER DEFAULT 1,
    detected_offline INTEGER DEFAULT 0,
    last_auto_rejoin REAL    DEFAULT 0,
    created_at       REAL    DEFAULT 0
);
CREATE TABLE IF NOT EXISTS events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER,
    username   TEXT,
    type       TEXT,
    message    TEXT,
    created_at REAL
);
CREATE TABLE IF NOT EXISTS users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    salt     TEXT NOT NULL,
    pwd_hash TEXT NOT NULL,
    created  REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
    token   TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires REAL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS devices (
    name         TEXT PRIMARY KEY,
    mode         TEXT    DEFAULT '',
    cpu          REAL    DEFAULT 0,
    cpu_cores    INTEGER DEFAULT 0,
    cpu_temp     REAL    DEFAULT 0,
    cpu_freq     INTEGER DEFAULT 0,
    ram_used_mb  REAL    DEFAULT 0,
    ram_total_mb REAL    DEFAULT 0,
    ram_pct      REAL    DEFAULT 0,
    gpu          REAL    DEFAULT 0,
    gpu_temp     REAL    DEFAULT 0,
    gpu_name     TEXT    DEFAULT '',
    battery      REAL    DEFAULT 0,
    last_seen    REAL    DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_events_created ON events(created_at DESC);
"""

MIGRATIONS = [
    ("auto_rejoin", "ALTER TABLE accounts ADD COLUMN auto_rejoin INTEGER DEFAULT 1"),
    ("detected_offline", "ALTER TABLE accounts ADD COLUMN detected_offline INTEGER DEFAULT 0"),
    ("last_auto_rejoin", "ALTER TABLE accounts ADD COLUMN last_auto_rejoin REAL DEFAULT 0"),
    ("join_link", "ALTER TABLE accounts ADD COLUMN join_link TEXT DEFAULT ''"),
    ("rejoin_streak", "ALTER TABLE accounts ADD COLUMN rejoin_streak INTEGER DEFAULT 0"),
]


def parse_game_link(text: str) -> tuple[str, str, str]:
    """Tách (place_id, job_id, join_link) tu so hoac link web/private/deeplink.
    Giong parse_game_link ben menu (Termux)."""
    s = (text or "").strip()
    if not s:
        return "", "", ""
    if s.isdigit():
        return s, "", ""
    place, job, link = "", "", ""
    m = re.search(r"placeId=(\d+)", s)
    if m:
        place = m.group(1)
    if not place:
        m = re.search(r"/games/(\d+)", s)
        if m:
            place = m.group(1)
    m = re.search(r"gameInstanceId=([\w\-]+)", s)
    if m:
        job = m.group(1)
    if "privateServerLinkId" in s or s.startswith(("http://", "https://", "roblox://")):
        link = s
    return place, job, link

_CONN: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _CONN
    if _CONN is None:
        _CONN = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=15)
        _CONN.row_factory = sqlite3.Row
        _CONN.execute("PRAGMA journal_mode=WAL")
    return _CONN


def init_db() -> None:
    with _LOCK:
        conn().executescript(SCHEMA)
        cols = {r["name"] for r in conn().execute("PRAGMA table_info(accounts)")}
        for name, ddl in MIGRATIONS:
            if name not in cols:
                conn().execute(ddl)
        conn().commit()


def get_settings() -> dict:
    with _LOCK:
        rows = conn().execute("SELECT key, value FROM settings").fetchall()
    s = dict(DEFAULT_SETTINGS)
    s.update({r["key"]: r["value"] for r in rows})
    return s


# ============================================================ THONG BAO
def _send_discord(webhook: str, event: str, title: str, subtitle: str,
                  rows: list, screenshot: bytes | None, note: str = "") -> None:
    """Gui 1 tin Discord trong thread rieng."""
    def _run():
        try:
            ok, detail = _notify.send(webhook, event, title, subtitle, rows, screenshot,
                                      note=note)
            if not ok:
                print(f"[notify] that bai ({event}): {detail}")
        except Exception as e:
            print(f"[notify] loi: {e}")
    threading.Thread(target=_run, daemon=True).start()


def _flush_pending(device: str, screenshot: bytes | None, note: str = "") -> None:
    """Gui cac tin dang doi anh cua 1 thiet bi (co anh hoac khong)."""
    if _notify is None:
        return
    with _NOTIFY_LOCK:
        pend = _PENDING_SHOTS.pop(device, [])
        _SHOT_REQ.pop(device, None)
    if not pend:
        return
    webhook = (get_settings().get("discord_webhook") or "").strip()
    if not webhook:
        return
    for p in pend:
        _send_discord(webhook, p["event"], p["title"], p["subtitle"], p["rows"], screenshot,
                      note=note)


def fire_notify(event: str, title: str, subtitle: str = "", rows=None,
                subject: str = "", device: str = "") -> None:
    """Gui thong bao Discord trong luong rieng, khong chan request.

    Neu thiet bi CHUA CO anh man hinh moi -> tam ngung tin, xin agent
    chup gui ngay, den anh thi gui kem anh trong game (toi da 30s).
    """
    if _notify is None:
        return
    st = get_settings()
    if st.get("notify_enabled") != "1":
        return
    webhook = (st.get("discord_webhook") or "").strip()
    if not webhook:
        return
    enabled = {e.strip() for e in (st.get("notify_events") or "").split(",") if e.strip()}
    if event not in enabled:
        return

    cooldown = max(5, int(float(st.get("notify_cooldown") or 60)))
    key = f"{event}:{subject}"
    now = time.time()
    with _NOTIFY_LOCK:
        if now - _NOTIFY_LAST.get(key, 0) < cooldown:
            return
        _NOTIFY_LAST[key] = now
        shot = _SCREENSHOTS.get(device)

    screenshot = shot[1] if shot and (now - shot[0]) < 300 else None

    if screenshot is None and device:
        # may da bao la KHONG chup duoc man hinh -> gui luon kem ly do
        sup = _SHOT_SUPPORT.get(device)
        if sup is not None and not sup[0]:
            ly_do = sup[1] or "may khong chup duoc man hinh"
            _send_discord(webhook, event, title, subtitle, list(rows or ()), None,
                          note=f"Máy không chụp được màn hình ({ly_do})")
            return
        # xin agent chup man hinh ngay + nap tin lai den khi anh ve
        with _NOTIFY_LOCK:
            _PENDING_SHOTS.setdefault(device, []).append({
                "event": event, "title": title, "subtitle": subtitle,
                "rows": list(rows or ()), "ts": now,
            })
            _SHOT_REQ[device] = now
        return

    _send_discord(webhook, event, title, subtitle, list(rows or ()), screenshot)


# ============================================================ TIEN ICH
def log_event(account_id, username, etype, message) -> None:
    with _LOCK:
        conn().execute(
            "INSERT INTO events(account_id, username, type, message, created_at) VALUES (?,?,?,?,?)",
            (account_id, username, etype, message, time.time()),
        )
        conn().commit()


def build_rejoin_url(place_id: str) -> str:
    place_id = (place_id or "").strip()
    if not place_id:
        return ""
    return f"https://www.roblox.com/games/{place_id}?launchmode=play"


def build_deeplink(place_id: str, job_id: str = "") -> str:
    place_id = (place_id or "").strip()
    if not place_id:
        return ""
    link = f"roblox://placeId={place_id}"
    job_id = (job_id or "").strip()
    if job_id:
        link += f"&gameInstanceId={job_id}"
    return link


def _valid_place(p: str) -> bool:
    """Place ID hop le: CHI so, <=13 chu so (Blox Fruits: 2753915549)."""
    p = (p or "").strip()
    return bool(p.isdigit()) and len(p) <= 13


def _valid_link(s: str) -> bool:
    """Link rejoin hop le: bat dau roblox:// hoac https://www.roblox.com..."""
    s = (s or "").strip()
    return bool(s) and s.startswith(("roblox://", "https://www.roblox.com", "https://roblox.com", "http://www.roblox.com"))


def _auto_block_reason(r: sqlite3.Row, st: dict, now: float) -> str:
    """Lý do tại sao acc này CHƯA được tự rejoin — hiện ngay trên thẻ acc."""
    if st.get("auto_rejoin") != "1":
        return "Công tắc 'Tự động rejoin' trong Cài đặt đang TẮT (bấm Lưu sau khi bật)"
    if not r["auto_rejoin"]:
        return "Công tắc 'Tự động' trên thẻ acc này đang TẮT"
    if not r["detected_offline"]:
        return ""  # đang online hoặc chưa xác nhận rớt — không cần rejoin
    pid = (r["place_id"] or "").strip()
    has_link = _valid_link(r["join_link"])
    if not (_valid_place(pid) or has_link):
        return "Place ID sai (phải đúng số game: Blox Fruits 2753915549) và không có link server hợp lệ — sửa acc ngay"
    streak = r["rejoin_streak"] if "rejoin_streak" in r.keys() else 0
    cooldown = max(10, int(float(st.get("auto_rejoin_cooldown") or 60)))
    eff = cooldown if streak < 3 else max(cooldown, 120)
    rest = eff - (now - r["last_auto_rejoin"])
    if rest > 0:
        if streak >= 3:
            return f"Phanh an toàn: nghỉ thêm {int(rest)}s vì rejoin {streak} lần liên tục không vào được (kiểm tra Place ID/link!)"
        return f"Nghỉ giữa 2 lần tự rejoin — còn khoảng {int(rest)}s"
    return ""  # đủ điều kiện — heartbeat tới sẽ tự bắn


def row_to_account(row: sqlite3.Row, now: float | None = None) -> dict:
    now = now or time.time()
    d = dict(row)
    if d["rejoin_requested"] and (now - d["rejoin_requested"]) < REJOIN_WINDOW:
        d["status"] = "rejoining"
    elif d["detected_offline"]:
        d["status"] = "offline"
    elif d["last_seen"] and (now - d["last_seen"]) <= STALE_SECONDS:
        d["status"] = "online"
    else:
        d["status"] = "offline"
    d["rejoin_url"] = build_rejoin_url(d["place_id"])
    d["deeplink"] = build_deeplink(d["place_id"], d["job_id"])
    return d


def count_rejoin_today() -> int:
    t = time.localtime()
    midnight = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))
    with _LOCK:
        row = conn().execute(
            "SELECT COUNT(*) AS c FROM events WHERE type IN ('rejoin','auto_rejoin') AND created_at>=?",
            (midnight,),
        ).fetchone()
    return int(row["c"])


def match(pattern: str, path: str) -> dict | None:
    pp = [p for p in pattern.strip("/").split("/") if p]
    ap = [p for p in path.strip("/").split("/") if p]
    if len(pp) != len(ap):
        return None
    params: dict[str, str] = {}
    for a, b in zip(pp, ap):
        if a.startswith("{") and a.endswith("}"):
            params[a[1:-1]] = b
        elif a != b:
            return None
    return params


# ============================================================ ROUTER
# ============================================================ XAC THUC DANG NHAP
SESSION_COOKIE = "rejoin_session"
SESSION_TTL = 12 * 3600   # đăng nhập tối đa 12 GIỜ rồi hết hạn (không treo dài ngày)


def _hash_pwd(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()


def create_user(username: str, password: str) -> tuple[bool, str]:
    username = (username or "").strip()
    if not username or len(username) > 40 or " " in username:
        return False, "Tên đăng nhập không hợp lệ (không có dấu cách, dưới 40 ký tự)"
    if len(password or "") < 4:
        return False, "Mật khẩu tối thiểu 4 ký tự"
    try:
        salt = secrets.token_hex(16)
        conn().execute(
            "INSERT INTO users (username, salt, pwd_hash, created) VALUES (?,?,?,?)",
            (username, salt, _hash_pwd(password, salt), time.time()),
        )
        conn().commit()
        return True, ""
    except sqlite3.IntegrityError:
        return False, "Tên đăng nhập đã tồn tại"


def verify_user(username: str, password: str) -> int | None:
    row = conn().execute(
        "SELECT id, salt, pwd_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    if not row:
        return None
    if hmac.compare_digest(_hash_pwd(password, row["salt"]), row["pwd_hash"]):
        return row["id"]
    return None


def create_session(user_id: int) -> str:
    token = secrets.token_hex(32)
    now = time.time()
    conn().execute(
        "INSERT INTO sessions (token, user_id, expires) VALUES (?,?,?)",
        (token, user_id, now + SESSION_TTL),
    )
    conn().execute("DELETE FROM sessions WHERE expires < ?", (now,))
    conn().commit()
    return token


def session_user(token: str) -> str | None:
    if not token:
        return None
    row = conn().execute(
        "SELECT u.username AS name FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.token = ? AND s.expires > ?",
        (token, time.time()),
    ).fetchone()
    return row["name"] if row else None


def delete_session(token: str) -> None:
    if token:
        conn().execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn().commit()


def ensure_default_user() -> None:
    # Xoá sạch session cũ mỗi lần khởi động -> mọi phiên đăng nhập "treo"
    # từ phiên bản trước (cookie 30 ngày) đều hết hiệu lực ngay
    conn().execute("DELETE FROM sessions")
    conn().commit()

    n = conn().execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    # Bien moi truong REJOIN_ADMIN_USER / REJOIN_ADMIN_PASS:
    # dat 1 lan tren Render (Environment) -> moi lan khoi dong se dam bao
    # tai khoan nay ton tai voi mat khau nay -> tk KHONG bi mat khi Render restart.
    env_user = os.environ.get("REJOIN_ADMIN_USER", "").strip()
    env_pass = os.environ.get("REJOIN_ADMIN_PASS", "")
    if env_user and env_pass:
        row = conn().execute("SELECT id FROM users WHERE username = ?", (env_user,)).fetchone()
        if row:
            salt = secrets.token_hex(16)
            conn().execute(
                "UPDATE users SET salt = ?, pwd_hash = ? WHERE id = ?",
                (salt, _hash_pwd(env_pass, salt), row["id"]),
            )
        else:
            ok, err = create_user(env_user, env_pass)
            if ok:
                print(f"[tai khoan] da tao tai khoan tu bien moi truong: {env_user}")
            else:
                print(f"[tai khoan] khong tao duoc tu bien moi truong: {err}")
        conn().commit()
        if n == 0:
            print("            (tk luu qua bien moi truong -> khong so mat khi Render restart)")
        return

    if n == 0:
        # KHONG tu tao admin/admin nua — nguoi mo web dau tien phai TU TAO
        # tai khoan (man hinh "Tao tai khoan dau tien" tren trang dang nhap)
        print("[tai khoan] chua co tai khoan nao -> mo web se hien manh 'TAO TAI KHOAN DAU TIEN'")
        print("            Nguoi tao dau tien la chu web. Dat REJOIN_SETUP_CODE de khoa manh nay.")
        print("            Muon tk khong bi mat khi Render restart: dat REJOIN_ADMIN_USER + REJOIN_ADMIN_PASS")


def _pending_flusher() -> None:
    """Thread nen: moi 5s_gui tin doi anh qua han (khong anh) — phong
    truong hop thiet bi khong con heartbeat nua."""
    while True:
        time.sleep(5)
        try:
            now = time.time()
            with _NOTIFY_LOCK:
                stale = [d for d, lst in _PENDING_SHOTS.items()
                         if lst and now - lst[0]["ts"] > _SHOT_WAIT_MAX]
            for d in stale:
                _flush_pending(d, None,
                               note="Agent không gửi ảnh về kịp (có thể agent cũ chưa cập nhật, "
                                    "hoặc máy không chụp được màn hình — chạy menu 12 để test)")
        except Exception:
            pass


# ============================================================ SAO LUU CLOUD (Gist)
# Render FREE xoa database moi lan deploy/restart -> sao luu toan bo
# (tai khoan + acc + cai dat + webhook) len GitHub Gist, tu phuc hoi khi khoi dong.
# Bat: dat bien moi truong REJOIN_GIST_TOKEN = GitHub PAT (quyen gist).
BACKUP_FILE = "rejoin-backup.json"
_BACKUP_MD5 = {"h": ""}


def _backup_token() -> str:
    return (os.environ.get("REJOIN_GIST_TOKEN", "") or "").strip()


def _gist_api(method: str, path: str, body: dict | None = None) -> dict:
    import urllib.error
    import urllib.request
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        "https://api.github.com" + path, data=data,
        headers={"Accept": "application/vnd.github+json",
                 "Authorization": "Bearer " + _backup_token(),
                 "Content-Type": "application/json",
                 "User-Agent": "rejoin-manager"},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads((r.read() or b"{}").decode() or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise RuntimeError("token REJOIN_GIST_TOKEN sai hoac het han (401)") from None
        raise RuntimeError(f"GitHub API {e.code}: {e.reason}") from None


def _backup_payload() -> dict:
    with _LOCK:
        users = [dict(r) for r in conn().execute(
            "SELECT username, salt, pwd_hash, created FROM users ORDER BY id").fetchall()]
        settings = {r["key"]: r["value"] for r in
                    conn().execute("SELECT key, value FROM settings").fetchall()}
        accounts = [dict(r) for r in conn().execute(
            "SELECT username, display_name, place_id, job_id, device, note, status,"
            " rejoin_count, auto_rejoin, last_auto_rejoin, created_at, last_seen"
            " FROM accounts ORDER BY id").fetchall()]
    return {"saved_at": time.time(), "users": users,
            "settings": settings, "accounts": accounts}


def _backup_gist_id() -> str:
    data = _gist_api("GET", "/gists?per_page=100")
    if isinstance(data, list):
        for g in data:
            if BACKUP_FILE in (g.get("files") or {}):
                return g.get("id") or ""
    return ""


def _backup_upload() -> None:
    if not _backup_token():
        return
    payload = json.dumps(_backup_payload(), ensure_ascii=False)
    files = {BACKUP_FILE: {"content": payload}}
    gid = _backup_gist_id()
    if gid:
        _gist_api("PATCH", f"/gists/{gid}", {"files": files})
    else:
        data = _gist_api("POST", "/gists",
                         {"description": "Rejoin Manager backup (tu dong)",
                          "public": False, "files": files})
        gid = data.get("id") or "?"
    print(f"[backup] da sao luu du lieu len GitHub Gist ({str(gid)[:10]}…)")


def _backup_restore() -> None:
    """Lay snapshot tu Gist nap vao DB — chi goi 1 lan khi khoi dong."""
    if not _backup_token():
        return
    try:
        gid = _backup_gist_id()
        if not gid:
            print("[backup] chua co Gist sao luu -> se tu tao khi co du lieu")
            return
        data = _gist_api("GET", f"/gists/{gid}")
        raw = ((data.get("files") or {}).get(BACKUP_FILE) or {}).get("content") or ""
        snap = json.loads(raw)
        users = snap.get("users") or []
        accs = snap.get("accounts") or []
        st = snap.get("settings") or {}
        with _LOCK:
            for u in users:
                row = conn().execute("SELECT id FROM users WHERE username=?",
                                     (u.get("username", ""),)).fetchone()
                if row:
                    conn().execute("UPDATE users SET salt=?, pwd_hash=? WHERE id=?",
                                   (u["salt"], u["pwd_hash"], row["id"]))
                else:
                    conn().execute(
                        "INSERT INTO users(username, salt, pwd_hash, created) VALUES (?,?,?,?)",
                        (u.get("username", ""), u.get("salt", ""), u.get("pwd_hash", ""),
                         u.get("created") or time.time()))
            for k, v in st.items():
                conn().execute("INSERT OR REPLACE INTO settings(key,value) VALUES (?,?)", (k, v))
            for a in accs:
                row = conn().execute("SELECT id FROM accounts WHERE username=?",
                                     (a.get("username", ""),)).fetchone()
                if row:
                    conn().execute(
                        "UPDATE accounts SET display_name=?, place_id=?, job_id=?, device=?,"
                        " note=?, rejoin_count=?, auto_rejoin=?, last_auto_rejoin=?, created_at=?"
                        " WHERE id=?",
                        (a.get("display_name", ""), a.get("place_id", ""), a.get("job_id", ""),
                         a.get("device", ""), a.get("note", ""),
                         int(a.get("rejoin_count") or 0), 1 if a.get("auto_rejoin", 1) else 0,
                         a.get("last_auto_rejoin") or 0, a.get("created_at") or 0, row["id"]))
                else:
                    conn().execute(
                        "INSERT INTO accounts(username, display_name, place_id, job_id, device,"
                        " note, status, rejoin_count, auto_rejoin, last_auto_rejoin, created_at)"
                        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (a.get("username", ""), a.get("display_name", ""), a.get("place_id", ""),
                         a.get("job_id", ""), a.get("device", ""), a.get("note", ""),
                         "offline", int(a.get("rejoin_count") or 0),
                         1 if a.get("auto_rejoin", 1) else 0,
                         a.get("last_auto_rejoin") or 0, a.get("created_at") or time.time()))
            conn().commit()
        print(f"[backup] DA PHUC HOI: {len(users)} tai khoan, {len(accs)} acc, "
              f"{len(st)} cai dat — deploy khong mat du lieu nua!")
    except Exception as e:
        print(f"[backup] khong phuc hoi duoc ({e}) — van chay voi DB hien tai")


def _backup_loop() -> None:
    """Kiem tra moi 60s: du lieu thay doi thi gui snapshot len Gist."""
    if not _backup_token():
        return
    time.sleep(15)  # cho phuc hoi xong roi moi sao luu lan dau
    while True:
        try:
            snap = _backup_payload()
            h = hashlib.md5(json.dumps(snap, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if h != _BACKUP_MD5["h"]:
                # khong ghi de backup bang DB RONG (vua deploy xong chua co gi)
                if snap["users"] or snap["accounts"] or snap["settings"]:
                    _backup_upload()
                _BACKUP_MD5["h"] = h
        except Exception as e:
            print(f"[backup] loi: {e}")
            time.sleep(120)  # loi mang/token -> nghi lau
        time.sleep(60)


ROUTES: list[tuple[str, str, callable]] = []


def route(method: str, pattern: str):
    def deco(fn):
        ROUTES.append((method.upper(), pattern, fn))
        return fn
    return deco


class Handler(BaseHTTPRequestHandler):
    server_version = "RejoinManager/1.0"
    protocol_version = "HTTP/1.1"

    # ---------------------------------------------------------- helpers
    def log_message(self, fmt, *args):  # tat log mac dinh cho gon
        pass

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _json(self, obj, code=200, headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _static(self, path: str) -> None:
        rel = path[len("/static/"):] if path.startswith("/static/") else path.lstrip("/")
        root = STATIC_DIR.resolve()
        target = (STATIC_DIR / rel).resolve()
        if root not in target.parents and target != root:
            return self._json({"error": "forbidden"}, 403)
        if not target.is_file():
            return self._json({"error": "not_found"}, 404)
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _session_token(self) -> str:
        raw = self.headers.get("Cookie", "")
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == SESSION_COOKIE:
                return v.strip()
        return ""

    def _redirect(self, to: str) -> None:
        self.send_response(302)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ---------------------------------------------------------- dispatch
    def _handle(self, method: str) -> None:
        try:
            parsed = urlparse(self.path)
            path = parsed.path or "/"
            if len(path) > 1:
                path = path.rstrip("/")
            qs = parse_qs(parsed.query)

            # ---------------- kiem tra dang nhap ----------------
            # mo cho moi nguoi: trang login, api login/logout/ping, api cua agent
            # con lai deu phai co session hop le
            PUBLIC = ("/api/login", "/api/logout", "/api/ping",
                      "/api/auth/state", "/api/register")
            user = session_user(self._session_token())

            if path == "/":
                return self._static("/static/index.html") if user else self._redirect("/login")
            if path == "/login":
                return self._redirect("/") if user else self._static("/static/login.html")
            if path.startswith("/static/"):
                return self._static(path)
            if not (user or path in PUBLIC or path.startswith("/api/agent/")):
                if path.startswith("/api/"):
                    return self._json({"error": "Cần đăng nhập"}, 401)
                return self._redirect("/login")

            for m, pattern, fn in ROUTES:
                if m != method:
                    continue
                params = match(pattern, path)
                if params is None:
                    continue
                return fn(self, params, qs)

            self._json({"error": "not_found"}, 404)
        except BrokenPipeError:
            pass
        except Exception as exc:  # tra loi gon, khong chet server
            try:
                self._json({"error": f"server_error: {exc}"}, 500)
            except Exception:
                pass

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PATCH(self):
        self._handle("PATCH")

    def do_DELETE(self):
        self._handle("DELETE")


# ============================================================ API: HE THONG
@route("GET", "/api/ping")
def api_ping(h: Handler, params, qs):
    h._json({"ok": True, "time": time.time(), "stale_seconds": STALE_SECONDS})


# ============================================================ API: DANG NHAP
@route("POST", "/api/login")
def api_login(h: Handler, params, qs):
    b = h._body()
    username = (b.get("username") or "").strip()
    password = b.get("password") or ""
    uid = verify_user(username, password)
    if uid is None:
        time.sleep(0.8)  # chậm lại khi sai — khó dò mật khẩu
        return h._json({"error": "Sai tài khoản hoặc mật khẩu"}, 401)
    token = create_session(uid)
    # KHÔNG có Max-Age -> cookie chỉ sống trong phiên trình duyệt:
    # đóng tab/trình duyệt là phải đăng nhập lại, không còn "tk treo"
    cookie = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax"
    h._json({"ok": True, "username": username}, headers={"Set-Cookie": cookie})


@route("GET", "/api/auth/state")
def api_auth_state(h: Handler, params, qs):
    """Trạng thái đăng nhập — công khai, trang login dùng để chọn chế độ."""
    n = conn().execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    user = session_user(h._session_token())
    h._json({
        "ok": True,
        "has_users": n > 0,
        "need_code": bool(os.environ.get("REJOIN_SETUP_CODE", "").strip()),
        "logged_in": user is not None,
        "username": user,
    })


@route("POST", "/api/register")
def api_register(h: Handler, params, qs):
    """Tạo tài khoản ĐẦU TIÊN — chỉ mở khi chưa có tài khoản nào."""
    n = conn().execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    if n > 0:
        return h._json({"error": "Đã có tài khoản rồi — hãy đăng nhập"}, 403)
    b = h._body()  # chỉ đọc 1 lần — đọc lại sẽ treo stream
    required_code = os.environ.get("REJOIN_SETUP_CODE", "").strip()
    if required_code:
        if (b.get("code") or "").strip() != required_code:
            time.sleep(0.5)
            return h._json({"error": "Mã thiết lập không đúng"}, 403)
    password = b.get("password") or ""
    if password != (b.get("password2") or ""):
        return h._json({"error": "Mật khẩu nhập lại chưa khớp"}, 400)
    ok, err = create_user(b.get("username") or "", password)
    if not ok:
        return h._json({"error": err}, 400)
    uid = verify_user(b.get("username") or "", password)
    token = create_session(uid)
    cookie = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax"
    h._json({"ok": True, "username": (b.get("username") or "").strip()},
            headers={"Set-Cookie": cookie})


@route("POST", "/api/logout")
def api_logout(h: Handler, params, qs):
    delete_session(h._session_token())
    cookie = f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
    h._json({"ok": True}, headers={"Set-Cookie": cookie})


@route("GET", "/api/users")
def api_users(h: Handler, params, qs):
    rows = conn().execute("SELECT id, username, created FROM users ORDER BY id").fetchall()
    h._json({"ok": True, "users": [dict(r) for r in rows]})


@route("GET", "/api/me")
def api_me(h: Handler, params, qs):
    h._json({"ok": True, "username": session_user(h._session_token())})


@route("POST", "/api/users")
def api_users_add(h: Handler, params, qs):
    b = h._body()
    ok, err = create_user(b.get("username") or "", b.get("password") or "")
    if not ok:
        return h._json({"error": err}, 400)
    h._json({"ok": True})


@route("DELETE", "/api/users/{id}")
def api_users_del(h: Handler, params, qs):
    uid = int(params["id"])
    n = conn().execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    if n <= 1:
        return h._json({"error": "Phải còn lại ít nhất 1 tài khoản"}, 400)
    if not conn().execute("SELECT id FROM users WHERE id = ?", (uid,)).fetchone():
        return h._json({"error": "not_found"}, 404)
    conn().execute("DELETE FROM users WHERE id = ?", (uid,))
    conn().execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
    conn().commit()
    h._json({"ok": True})


@route("POST", "/api/users/{id}/password")
def api_users_pwd(h: Handler, params, qs):
    uid = int(params["id"])
    pwd = (h._body().get("password") or "")
    if len(pwd) < 4:
        return h._json({"error": "Mật khẩu tối thiểu 4 ký tự"}, 400)
    if not conn().execute("SELECT id FROM users WHERE id = ?", (uid,)).fetchone():
        return h._json({"error": "not_found"}, 404)
    salt = secrets.token_hex(16)
    conn().execute(
        "UPDATE users SET salt = ?, pwd_hash = ? WHERE id = ?",
        (salt, _hash_pwd(pwd, salt), uid),
    )
    conn().execute("DELETE FROM sessions WHERE user_id = ?", (uid,))  # buoc dang nhap lai
    conn().commit()
    h._json({"ok": True})


@route("GET", "/api/settings")
def api_get_settings(h: Handler, params, qs):
    h._json({"settings": get_settings()})


@route("POST", "/api/settings")
def api_set_settings(h: Handler, params, qs):
    b = h._body()
    with _LOCK:
        for key in DEFAULT_SETTINGS:
            if key not in b:
                continue
            raw = str(b.get(key)).strip()
            if key in ("auto_rejoin", "notify_enabled"):
                val = "1" if raw in ("1", "true", "True", "on", "yes") else "0"
            elif key == "discord_webhook":
                if raw:
                    if not (raw.startswith("http://") or raw.startswith("https://")):
                        return h._json({"error": "Webhook phai bat dau bang http:// hoac https://"}, 400)
                    # neu tro toi Discord that thi bat buoc dung duong dan webhook
                    if "discord.com/api/webhooks" in raw or "discordapp.com/api/webhooks" in raw:
                        if "/api/webhooks/" not in raw:
                            return h._json({"error": "Thieu duong dan /api/webhooks/"}, 400)
                val = raw
            elif key == "notify_events":
                allow = {"auto_rejoin", "rejoin", "offline", "online", "device_hot"}
                val = ",".join(e.strip() for e in raw.split(",") if e.strip() in allow)
            elif key in NUMERIC_SETTINGS:
                try:
                    val = str(max(1, int(float(raw))))
                except (TypeError, ValueError):
                    continue
            else:
                continue
            conn().execute(
                "INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (key, val)
            )
        conn().commit()
    h._json({"ok": True, "settings": get_settings()})


# ============================================================ API: DASHBOARD
@route("GET", "/api/state")
def api_state(h: Handler, params, qs):
    st_live = get_settings()  # NGOAI _LOCK (get_settings tu khoá — tránh deadlock)
    now_s = time.time()
    with _LOCK:
        rows = conn().execute(
            "SELECT * FROM accounts ORDER BY username COLLATE NOCASE"
        ).fetchall()
        accounts = []
        for r in rows:
            a = row_to_account(r)
            try:
                a["auto_block"] = _auto_block_reason(r, st_live, now_s)
            except Exception:
                a["auto_block"] = ""
            accounts.append(a)
        ev = conn().execute(
            "SELECT * FROM events ORDER BY created_at DESC LIMIT 60"
        ).fetchall()
        events = [dict(e) for e in ev]
        dev = conn().execute("SELECT * FROM devices ORDER BY name COLLATE NOCASE").fetchall()
        now = time.time()
        devices = []
        for d in dev:
            item = dict(d)
            item["online"] = bool(item["last_seen"]) and (now - item["last_seen"]) <= STALE_SECONDS * 3
            devices.append(item)
    stats = {
        "total": len(accounts),
        "online": sum(1 for a in accounts if a["status"] == "online"),
        "offline": sum(1 for a in accounts if a["status"] == "offline"),
        "rejoining": sum(1 for a in accounts if a["status"] == "rejoining"),
        "rejoin_today": count_rejoin_today(),
        "devices": len(devices),
        "devices_online": sum(1 for d in devices if d["online"]),
    }
    h._json({
        "accounts": accounts,
        "events": events,
        "devices": devices,
        "stats": stats,
        "settings": get_settings(),
        "stale_seconds": STALE_SECONDS,
        "server_time": time.time(),
    })


@route("POST", "/api/accounts")
def api_create_account(h: Handler, params, qs):
    b = h._body()
    username = (b.get("username") or "").strip()
    if not username:
        return h._json({"error": "Thiếu tên tài khoản"}, 400)
    auto = 1 if str(b.get("auto_rejoin", 1)) in ("1", "true", "True", "on") else 0
    # chap nhan ca dan LINK thay cho place_id — tu tach place/job/link
    place_in = (b.get("place_id") or "").strip()
    job_in = (b.get("job_id") or "").strip()
    link_in = (b.get("join_link") or "").strip()
    if not place_in.isdigit():
        p, j, l = parse_game_link(place_in)
        place_in = p or place_in
        job_in = job_in or j
        link_in = link_in or l
    if link_in and not place_in.isdigit():
        p, j, _ = parse_game_link(link_in)
        place_in = place_in or p
        job_in = job_in or j
    if place_in and not (place_in.isdigit() and len(place_in) <= 13):
        return h._json({"error": "Place ID CHỈ là số của game (Blox Fruits: 2753915549). "
                                 "Ní đang dán dãy số dài — xoá đi gõ đúng 10 số."}, 400)
    with _LOCK:
        try:
            cur = conn().execute(
                "INSERT INTO accounts(username, display_name, place_id, job_id, device, note, auto_rejoin, join_link, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    username,
                    (b.get("display_name") or "").strip(),
                    place_in,
                    job_in,
                    (b.get("device") or "").strip(),
                    (b.get("note") or "").strip(),
                    auto,
                    link_in,
                    time.time(),
                ),
            )
            conn().commit()
            aid = cur.lastrowid
        except sqlite3.IntegrityError:
            return h._json({"error": "Tài khoản đã tồn tại"}, 409)
    log_event(aid, username, "create", f"Thêm tài khoản {username}")
    h._json({"ok": True, "id": aid})


@route("PATCH", "/api/accounts/{id}")
def api_update_account(h: Handler, params, qs):
    aid = int(params["id"])
    b = h._body()
    fields, values = [], []
    for key in ("username", "display_name", "place_id", "job_id", "device", "note", "join_link"):
        if key in b:
            fields.append(f"{key}=?")
            values.append((b.get(key) or "").strip())
    if "place_id" in b:
        pid = (b.get("place_id") or "").strip()
        if pid and not (pid.isdigit() and len(pid) <= 13):
            return h._json({"error": "Place ID CHỈ là số của game (Blox Fruits: 2753915549). "
                                     "Ní đang dán dãy số dài — xoá đi gõ đúng 10 số."}, 400)
    if "join_link" in b:
        jl = (b.get("join_link") or "").strip()
        if jl and not _valid_link(jl):
            return h._json({"error": "Link server phải là link roblox://… hoặc https://www.roblox.com/… "
                                     "— dãy số/link lạ bị chặn. Không có server riêng thì XOÁ TRỐNG ô này."}, 400)
    if "auto_rejoin" in b:
        fields.append("auto_rejoin=?")
        values.append(1 if str(b.get("auto_rejoin")) in ("1", "true", "True", "on") else 0)
    if not fields:
        return h._json({"error": "Không có dữ liệu để cập nhật"}, 400)
    values.append(aid)
    with _LOCK:
        try:
            conn().execute(f"UPDATE accounts SET {', '.join(fields)} WHERE id=?", values)
            conn().commit()
        except sqlite3.IntegrityError:
            return h._json({"error": "Tên tài khoản đã tồn tại"}, 409)
    h._json({"ok": True})


@route("DELETE", "/api/accounts/{id}")
def api_delete_account(h: Handler, params, qs):
    aid = int(params["id"])
    with _LOCK:
        row = conn().execute("SELECT username FROM accounts WHERE id=?", (aid,)).fetchone()
        if not row:
            return h._json({"error": "not_found"}, 404)
        conn().execute("DELETE FROM accounts WHERE id=?", (aid,))
        conn().commit()
    log_event(None, row["username"], "delete", f"Xoá tài khoản {row['username']}")
    h._json({"ok": True})


def _issue_rejoin(aid: int, now: float, auto: bool = False) -> None:
    with _LOCK:
        conn().execute(
            "UPDATE accounts SET rejoin_requested=?, rejoin_ack=0, rejoin_count=rejoin_count+1, "
            "last_auto_rejoin=?, detected_offline=0, "
            "rejoin_streak = CASE WHEN ? THEN rejoin_streak+1 ELSE 0 END WHERE id=?",
            (now, now if auto else 0, 1 if auto else 0, aid),
        )
        conn().commit()


@route("POST", "/api/accounts/{id}/rejoin")
def api_rejoin(h: Handler, params, qs):
    aid = int(params["id"])
    with _LOCK:
        row = conn().execute("SELECT * FROM accounts WHERE id=?", (aid,)).fetchone()
        if not row:
            return h._json({"error": "not_found"}, 404)
        place_id, job_id, username = row["place_id"], row["job_id"], row["username"]
    _issue_rejoin(aid, time.time(), auto=False)
    log_event(aid, username, "rejoin", f"Yêu cầu rejoin {username}")
    fire_notify("rejoin", "Rejoin thủ công", f"Đã gửi lệnh rejoin cho {username}",
                [("Tài khoản", username), ("Thiết bị", row["device"] or "-")],
                subject=username, device=row["device"] or "")
    warning = "" if place_id else "Tài khoản chưa có Place ID nên agent không mở lại được game."
    h._json({
        "ok": True,
        "url": build_rejoin_url(place_id),
        "deeplink": build_deeplink(place_id, job_id),
        "warning": warning,
    })


@route("POST", "/api/accounts/{id}/clear")
def api_clear_rejoin(h: Handler, params, qs):
    aid = int(params["id"])
    with _LOCK:
        conn().execute("UPDATE accounts SET rejoin_requested=0, detected_offline=0 WHERE id=?", (aid,))
        conn().commit()
    h._json({"ok": True})


@route("POST", "/api/rejoin-all")
def api_rejoin_all(h: Handler, params, qs):
    """Rejoin tat ca cac acc dang tinh trang roi mang."""
    now = time.time()
    with _LOCK:
        rows = conn().execute(
            "SELECT * FROM accounts WHERE place_id != '' AND (last_seen = 0 OR ? - last_seen > ?)",
            (now, STALE_SECONDS),
        ).fetchall()
        for r in rows:
            _issue_rejoin(r["id"], now, auto=False)
    for r in rows:
        log_event(r["id"], r["username"], "rejoin", f"Rejoin hàng loạt {r['username']}")
    h._json({"ok": True, "count": len(rows)})


# ============================================================ API: AGENT
def _num(v, default=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


@route("POST", "/api/agent/heartbeat")
def api_agent_heartbeat(h: Handler, params, qs):
    body = h._body()
    device = (body.get("device") or "").strip()
    items = body.get("items") or []
    stats = body.get("device_stats") or {}
    now = time.time()

    # agent bao trang thai chup man hinh -> luu de khong giu tin doi anh vo ich
    if body.get("shot_ok") is not None:
        with _NOTIFY_LOCK:
            _SHOT_SUPPORT[device] = (bool(body.get("shot_ok")),
                                     str(body.get("shot_note") or "")[:100])
    if body.get("shot_ok") is False and _PENDING_SHOTS.get(device):
        with _NOTIFY_LOCK:
            note = (_SHOT_SUPPORT.get(device) or (False, ""))[1]
        _flush_pending(device, None,
                       note=f"Máy không chụp được màn hình ({note or 'chưa rõ lý do'})")

    with _LOCK:
        for it in items:
            if not isinstance(it, dict):
                continue
            uname = (it.get("username") or "").strip()
            if not uname:
                continue
            place_id = (it.get("place_id") or "").strip()
            job_id = (it.get("job_id") or "").strip()
            detected = (it.get("detected") or it.get("status") or "online").strip()
            state = (it.get("state") or "").strip()
            ly_do = {
                "kicked": "bị kick / server đóng",
                "app_closed": "app game đã tắt",
            }.get(state, "disconnect")

            row = conn().execute("SELECT * FROM accounts WHERE username=?", (uname,)).fetchone()
            if row is None:
                # agent tu them acc moi — chi nhan place ID HOP LE (bo qua rac)
                cur = conn().execute(
                    "INSERT INTO accounts(username, place_id, job_id, device, last_seen, status, created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (uname, place_id if _valid_place(place_id) else "",
                     job_id, device, now, "online", now),
                )
                conn().commit()
                log_event(cur.lastrowid, uname, "create", f"Agent tự thêm {uname}")
                continue

            if detected == "offline":
                # CHI nhan place ID hop le tu agent — rac bi bo qua,
                # giu nguyen place ID dang co (sua tren web se DUOC GIU)
                new_pid = place_id if _valid_place(place_id) else row["place_id"]
                conn().execute(
                    "UPDATE accounts SET last_seen=?, place_id=?, job_id=?, device=?, "
                    "detected_offline=1, rejoin_requested=0 WHERE id=?",
                    (now, new_pid, job_id or row["job_id"],
                     device or row["device"], row["id"]),
                )
                conn().commit()
                if not row["detected_offline"]:
                    log_event(row["id"], uname, "offline", f"{uname} {ly_do}")
                    fire_notify(
                        "offline", "Mất kết nối", f"{uname} {ly_do}",
                        [("Tài khoản", uname), ("Thiết bị", device or row["device"] or "-")],
                        subject=uname, device=device,
                    )
            else:
                new_pid = place_id if _valid_place(place_id) else row["place_id"]
                conn().execute(
                    "UPDATE accounts SET last_seen=?, place_id=?, job_id=?, device=?, "
                    "detected_offline=0, rejoin_requested=0, status='online', rejoin_streak=0 WHERE id=?",
                    (now, new_pid, job_id or row["job_id"],
                     device or row["device"], row["id"]),
                )
                conn().commit()
                if row["detected_offline"] or row["rejoin_requested"]:
                    log_event(row["id"], uname, "online", f"{uname} đã online trở lại")

        # ------------------------------------------------ luu thong so thiet bi
        if device and stats:
            conn().execute(
                "INSERT OR REPLACE INTO devices(name, mode, cpu, cpu_cores, cpu_temp, cpu_freq, "
                "ram_used_mb, ram_total_mb, ram_pct, gpu, gpu_temp, gpu_name, battery, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    device,
                    str(stats.get("mode") or ""),
                    round(_num(stats.get("cpu")), 1),
                    int(_num(stats.get("cpu_cores"))),
                    round(_num(stats.get("cpu_temp")), 1),
                    int(_num(stats.get("cpu_freq"))),
                    round(_num(stats.get("ram_used_mb")), 1),
                    round(_num(stats.get("ram_total_mb")), 1),
                    round(_num(stats.get("ram_pct")), 1),
                    round(_num(stats.get("gpu")), 1),
                    round(_num(stats.get("gpu_temp")), 1),
                    str(stats.get("gpu_name") or "")[:40],
                    round(_num(stats.get("battery")), 1),
                    now,
                ),
            )
            conn().commit()

            # canh bao thiet bi qua tai
            hot = int(float(get_settings().get("notify_hot") or 90))
            reasons = []
            if round(_num(stats.get("cpu")), 1) >= hot:
                reasons.append(f"CPU {stats.get('cpu'):.0f}%")
            if round(_num(stats.get("ram_pct")), 1) >= hot:
                reasons.append(f"RAM {stats.get('ram_pct'):.0f}%")
            if round(_num(stats.get("gpu")), 1) >= hot:
                reasons.append(f"GPU {stats.get('gpu'):.0f}%")
            if reasons:
                fire_notify(
                    "device_hot", "Thiết bị quá tải", " · ".join(reasons),
                    [("Thiết bị", device),
                     ("CPU", f"{_num(stats.get('cpu')):.0f}%"),
                     ("RAM", f"{_num(stats.get('ram_pct')):.0f}%"),
                     ("GPU", f"{_num(stats.get('gpu')):.0f}%"),
                     ("Nhiệt độ", f"{_num(stats.get('gpu_temp') or stats.get('cpu_temp')):.0f} C")],
                    subject=device, device=device,
                )

        # ------------------------------------------------ tu dong rejoin
        # ------------------------------------------------ tu dong rejoin
        # CHI rejoin khi agent thuc su bao "detected_offline".
        # KHONG BAO GIO rejoin theo hen gio / theo thoi gian tre.
        # Agent chi bao offline khi tien trinh game that su bien mat
        # (xem grace_seconds ben agent.py) - do la tin hieu disconnect that.
        st = get_settings()
        auto_fired: list[sqlite3.Row] = []
        if st["auto_rejoin"] == "1":
            cooldown = max(10, int(float(st["auto_rejoin_cooldown"])))
            # PHANH AN TOAN: rejoin 3+ lan lien tuc ma van offline -> nghi 2 phut
            # giua 2 lan, tranh vong lap vo han nhu acc co Place ID sai (933 lan!)
            rows_all = conn().execute(
                "SELECT * FROM accounts WHERE place_id != '' AND auto_rejoin = 1 "
                "AND detected_offline = 1"
            ).fetchall()
            for r in rows_all:
                streak = r["rejoin_streak"] if "rejoin_streak" in r.keys() else 0
                eff = cooldown if streak < 3 else max(cooldown, 120)
                if (now - r["last_auto_rejoin"]) <= eff:
                    continue
                # Place ID rac (qua dai / khong phai so) + khong co link -> khong rejoin duoc
                pid = (r["place_id"] or "").strip()
                if not (pid.isdigit() and len(pid) <= 13) and not (r["join_link"] or "").strip():
                    continue
                _issue_rejoin(r["id"], now, auto=True)
                auto_fired.append(r)

        # ------------------------------------------------ giao lenh cho agent
        query = "SELECT * FROM accounts WHERE rejoin_requested > 0 AND rejoin_ack < rejoin_requested AND place_id != ''"
        if device:
            query += " AND (device = ? OR device = '')"
            rows = conn().execute(query, (device,)).fetchall()
        else:
            rows = conn().execute(query).fetchall()

        actions: list[dict] = []
        for r in rows:
            actions.append({
                "username": r["username"],
                "place_id": r["place_id"],
                "job_id": r["job_id"],
                "url": build_rejoin_url(r["place_id"]),
                "deeplink": build_deeplink(r["place_id"], r["job_id"]),
                "join_link": r["join_link"] if "join_link" in r.keys() else "",
            })
            conn().execute("UPDATE accounts SET rejoin_ack=? WHERE id=?", (now, r["id"]))
        conn().commit()

    for r in auto_fired:
        log_event(r["id"], r["username"], "auto_rejoin", f"Tự động rejoin {r['username']} (disconnect)")
        fire_notify(
            "auto_rejoin", "Tự động rejoin", f"{r['username']} vừa bị disconnect",
            [("Tài khoản", r["username"]),
             ("Thiết bị", r["device"] or "-"),
             ("Lần rejoin", str(r["rejoin_count"] + 1))],
            subject=r["username"], device=r["device"] or "",
        )

    # ---------------------------------------- yeu cau agent chup man hinh
    # truoc het: tin doi anh qua 30s ma chua co anh -> gui luon khong anh
    with _NOTIFY_LOCK:
        stale = [d for d, lst in _PENDING_SHOTS.items()
                 if lst and now - lst[0]["ts"] > _SHOT_WAIT_MAX]
    for d in stale:
        _flush_pending(d, None,
                       note="Agent không gửi ảnh về kịp (có thể agent cũ chưa cập nhật, "
                            "hoặc máy không chụp được màn hình — chạy menu 12 để test)")
    # tin thong bao dang doi anh -> bao agent chup gui ngay
    with _NOTIFY_LOCK:
        req = _SHOT_REQ.get(device)
        has_pending = bool(_PENDING_SHOTS.get(device))
    if req and has_pending and (now - req) < (_SHOT_WAIT_MAX + 10):
        actions.append({"shot": True})

    h._json({"ok": True, "actions": actions, "server_time": now})


# ============================================================ API: THONG BAO
@route("POST", "/api/notify/test")
def api_notify_test(h: Handler, params, qs):
    if _notify is None:
        return h._json({"error": "Khong load duoc module notify.py"}, 500)
    b = h._body()
    webhook = (b.get("webhook") or get_settings().get("discord_webhook") or "").strip()
    if not webhook:
        return h._json({"error": "Chua co webhook"}, 400)
    ok, detail = _notify.send_test(webhook)
    h._json({"ok": ok, "detail": detail}, 200 if ok else 502)


@route("POST", "/api/agent/screenshot")
def api_agent_screenshot(h: Handler, params, qs):
    """Agent upload anh chup man hinh len, se duoc dinh kem vao thong bao."""
    b = h._body()
    device = (b.get("device") or "").strip()
    image_b64 = b.get("image") or ""
    if not device or not image_b64:
        return h._json({"error": "Thieu device hoac image"}, 400)
    try:
        raw = base64.b64decode(image_b64)
    except Exception:
        return h._json({"error": "image khong phai base64 hop le"}, 400)
    if len(raw) > MAX_SCREENSHOT:
        return h._json({"error": "Anh qua lon (toi da 8MB)"}, 413)
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return h._json({"error": "Anh phai la PNG"}, 400)
    with _NOTIFY_LOCK:
        _SCREENSHOTS[device] = (time.time(), raw)
    # anh da ve -> gui ngay cac tin thong bao dang doi anh cua thiet bi nay
    _flush_pending(device, raw)
    h._json({"ok": True, "size": len(raw)})


# ============================================================ MAIN
def main() -> None:
    init_db()
    ensure_default_user()
    _backup_restore()
    threading.Thread(target=_pending_flusher, daemon=True).start()
    threading.Thread(target=_backup_loop, daemon=True).start()
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print("=" * 56)
    print("  REJOIN MANAGER")
    print(f"  Dia chi   : http://{HOST}:{PORT}")
    print(f"  Database  : {DB_PATH}")
    n_users = len(sqlite3.connect(str(DB_PATH)).execute("SELECT * FROM users").fetchall())
    if n_users == 0:
        print("  Tai khoan : CHUA CO -> mo web se hien manh TAO TAI KHOAN DAU TIEN")
    else:
        print(f"  Tai khoan : {n_users} tk trong DB (mo web = phai dang nhap)")
    if _backup_token():
        print("  Sao luu   : BAT — tu luu du lieu len GitHub Gist (khong mat khi deploy)")
    else:
        print("  Sao luu   : TAT — dat REJOIN_GIST_TOKEN de khong mat du lieu khi deploy")
    print("=" * 56)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDung server.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
