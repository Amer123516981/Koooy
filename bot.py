# -*- coding: utf-8 -*-
# بوت رشق الإحالات — النسخة الكاملة مع كابتشا يدوي + نشر قصص
# + 🔥 رشق تصويتات تناهيد (كابتشا قوية) + استقرار اتصال V9 (منع 429 / flood)
# ═══ الجزء 1 من 4 ═══

import os, sys, subprocess, importlib.metadata

# ── تحميل الإعدادات من ملف .env المجاور للبوت ──
def _load_env():
    import os as _os
    _p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".env")
    if not _os.path.exists(_p):
        return
    try:
        with open(_p, encoding="utf-8") as _f:
            for _line in _f:
                _line = _line.strip()
                if not _line or _line.startswith("#") or "=" not in _line:
                    continue
                _k, _v = _line.split("=", 1)
                _k = _k.strip(); _v = _v.strip().strip('"').strip("'")
                if _k and _k not in _os.environ:
                    _os.environ[_k] = _v
    except Exception:
        pass

_load_env()

def install_requirements():
    try:
        importlib.metadata.version("pyrofork")
        print("✅ pyrofork موجود")
    except importlib.metadata.PackageNotFoundError:
        print("📦 تثبيت PyroFork المحدث...")
        subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "pyrogram"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--no-cache-dir", "pyrofork==2.3.46", "tgcrypto", "--quiet"])

print("="*50)
print("🤖 بوت رشق الإحالات")
print("="*50)
# ⚡ ما نثبّت شي عند الإقلاع إذا المكتبة موجودة (كان يأخّر التشغيل)
try:
    import pyrogram as _pg_check  # noqa: F401
except Exception:
    install_requirements()
print("⏳ تشغيل...\n")

import asyncio, sqlite3, time, random, base64, json, re, glob, zipfile, shutil, tempfile, unicodedata
import inspect as _inspect
from datetime import datetime, timedelta
from pyrogram import Client, filters, raw, types
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ChatType
from pyrogram.errors import FloodWait, SessionPasswordNeeded, UserAlreadyParticipant, UserDeactivated
import logging

logging.basicConfig(level=logging.WARNING)

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", "0"))

# ── دعم مالك ثانوي (Owner + Co-Owner) ──
def _parse_owner_ids():
    ids = []
    raw = (os.environ.get("OWNER_IDS") or "").replace(";", ",")
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    for key in ("CO_OWNER_ID", "SECOND_OWNER_ID", "OWNER_ID_2"):
        v = (os.environ.get(key) or "").strip()
        if v.isdigit():
            ids.append(int(v))
    if OWNER_ID:
        ids.insert(0, OWNER_ID)
    out = []
    for i in ids:
        if i and i not in out:
            out.append(i)
    return out

OWNER_IDS = _parse_owner_ids()
OWNER_IDS_TXT = " | ".join(str(i) for i in OWNER_IDS)

def is_owner(uid):
    try:
        return int(uid) in OWNER_IDS
    except Exception:
        return False

if not API_ID or not API_HASH or not BOT_TOKEN or not OWNER_ID:
    raise RuntimeError("ناقص متغير في Railway Variables: API_ID / API_HASH / BOT_TOKEN / OWNER_ID")

RESET_DB = False

BASE = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "store")
DATA = os.path.join(BASE, "data")
SESSIONS = os.path.join(BASE, "sessions")
BACKUPS = os.path.join(BASE, "backups")
TEMP = os.path.join(BASE, "temp")
PHOTOS_DIR = os.path.join(BASE, "photos")
DB_FILE = os.path.join(DATA, "bot.db")

for d in [BASE, DATA, SESSIONS, BACKUPS, TEMP, PHOTOS_DIR]:
    os.makedirs(d, exist_ok=True)

if RESET_DB:
    try:
        if os.path.exists(DB_FILE): os.remove(DB_FILE); print("🗑 حُذفت القاعدة")
        for f in glob.glob(f"{SESSIONS}/*"):
            try: os.remove(f)
            except: pass
    except Exception as e: print(f"⚠️ {e}")

try:
    _HAS_STYLE = "style" in _inspect.signature(InlineKeyboardButton.__init__).parameters
except Exception:
    _HAS_STYLE = False

STYLE_MARK = {"primary": "🔵", "success": "🟢", "danger": "🔴"}

def KbBtn(text, callback_data=None, url=None, style=None):
    if _HAS_STYLE and style:
        try: return InlineKeyboardButton(text, callback_data=callback_data, url=url, style=style)
        except TypeError: pass
    mark = STYLE_MARK.get(style or "")
    if mark and text and not text.startswith(("🔵", "🟢", "🔴")):
        text = f"{mark} {text}"
    return InlineKeyboardButton(text, callback_data=callback_data, url=url)

NORMAL_EMOJIS = ["👍", "👎", "❤️", "🔥", "🥰", "👏", "😁", "🤔", "🤯", "😱", "🤬", "😢", "🎉", "🤩", "🤮", "💩", "🙏", "👌", "😍", "💋", "🏆", "⚡️", "🍾", "💊", "😎", "🗿", "🆒", "💘", "🦄", "😘"]
SPECIAL_EMOJIS = ["🤍", "🖤", "🤎", "💜", "🧡", "💛", "💚", "💙", "❤️‍🔥", "🌟", "✨", "💫", "🎯", "🏅", "🥇", "🥈", "🥉", "🎖", "💪", "🤝", "🙌", "💢", "💥", "💦", "💨", "🌀", "🌈", "☀️", "💧", "💤", "🎵", "🎶", "🎧", "🎤", "🎬", "🎭", "🎨"]

# ═══════════════════════════════════════════════════════════════
#  ⚡ محرك السرعة: انتظار ذكي بدل النوم الثابت (sleep)
# ═══════════════════════════════════════════════════════════════
CLICK_PAUSE = 0.05     # بعد ضغط الزر
TURBO_PAUSE = 0.05     # بين دفعات الرشق الفائق
POLL_STEP = 0.12       # خطوة الانتظار الذكي
MSG_TIMEOUT = 4.5      # أقصى انتظار لرد البوت (V9: رُفعت من 2.5)
try:
    CAPTCHA_WAIT = int(os.environ.get("CAPTCHA_TIMEOUT") or 0) or 120
except Exception:
    CAPTCHA_WAIT = 120
_OWNER_CAP_FUT = {}    # كابتشا مشتركة بين كل الحسابات: مفتاح → Future

# ═══ V9: استقرار الاتصال ومنع الفلود (429 / Transport flood) ═══
V9_CONNECT_CONC = 6            # أقصى عدد اتصالات جديدة بنفس اللحظة
V9_CONNECT_GAP = (0.05, 0.30)  # فاصل عشوائي قبل كل اتصال جديد
V9_SLEEP_THRESHOLD = 90        # انتظار الفلود تلقائياً لحد 90 ثانية بدل فشل الطلب
V9_IDLE_TTL = 420              # ما نقفل اتصال ساكن قبل 7 دقائق
V9_CONNECT_RETRIES = 3         # 3 محاولات لكل اتصال
V9_DEAD_TTL = 1800             # جلسة ميتة → ما نعيد المحاولة 30 دقيقة
V9_DEAD_UNTIL = {}
V9_CONN_STAT = {"ok": 0, "fail": 0, "flood": 0, "retry": 0, "drop": 0, "dead": 0}
V9_SEM = {"s": None}
try:
    MAX_LIVE_CLIENTS = max(10, int(os.environ.get("MAX_LIVE_CLIENTS") or 45))
except Exception:
    MAX_LIVE_CLIENTS = 45
CAP_POLL_MAX = 0.4
CAP_WAIT_AFTER_CLICK = 5.0

V9_DEAD_ERRS = ("AuthKeyUnregistered", "AuthKeyInvalid", "AuthKeyDuplicated",
                "SessionRevoked", "SessionExpired", "UserDeactivated")

def _v9_sem():
    if V9_SEM["s"] is None:
        V9_SEM["s"] = asyncio.Semaphore(V9_CONNECT_CONC)
    return V9_SEM["s"]

async def _recent_msgs(client, chat, limit=6):
    """جلب آخر الرسائل عبر get_chat_history (get_messages ما بيها limit في pyrofork)"""
    out = []
    try:
        async for _m in client.get_chat_history(chat, limit=limit):
            if _m:
                out.append(_m)
    except Exception:
        return []
    return out

def _sp(x):
    try:
        return max(0.02, float(x) / 6.0)
    except Exception:
        return 0.02

async def wait_reply(client, bot_username, after_ts=0.0, timeout=None):
    deadline = time.time() + (timeout or MSG_TIMEOUT)
    step = 0.05
    while True:
        msgs = await _recent_msgs(client, bot_username, 4)
        for m in msgs:
            if not m:
                continue
            try:
                if after_ts and getattr(m, "date", None) and m.date.timestamp() < after_ts - 1:
                    continue
            except Exception:
                pass
            if m.text or m.caption or getattr(m, "reply_markup", None):
                return m
        if time.time() >= deadline:
            return None
        await asyncio.sleep(step)
        step = min(step * 1.8, 0.2)

async def _safe_answer_cb(cb, *args, **kwargs):
    """جواب فوري لزر إنلاين (يمنع علامة التحميل) — وما يوقف البوت لو الجواب انرسل قبلاً"""
    try:
        return await cb.answer(*args, **kwargs)
    except Exception:
        return None


async def wait_bot_msg(client, chat, after_ts=0.0, need_markup=True,
                       timeout=MSG_TIMEOUT, interval=POLL_STEP):
    """يرجّع أول رسالة جديدة من البوت بأسرع وقت — بدل asyncio.sleep(0.9/2)
    يرجع None إذا ما وصل شي خلال timeout"""
    deadline = time.time() + timeout
    while True:
        msgs = await _recent_msgs(client, chat, 4)
        for m in msgs:
            if not m:
                continue
            try:
                if after_ts and getattr(m, "date", None) and m.date.timestamp() < after_ts - 1:
                    continue
            except Exception:
                pass
            if need_markup and not getattr(m, "reply_markup", None):
                continue
            if m.text or m.caption or getattr(m, "reply_markup", None):
                return m
        if time.time() >= deadline:
            return None
        await asyncio.sleep(interval)

class DB:
    def __init__(self):
        self.c = sqlite3.connect(DB_FILE, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.execute("CREATE TABLE IF NOT EXISTS acc (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, username TEXT, first_name TEXT, user_id INTEGER UNIQUE, session_string TEXT, two_step TEXT, created_at TEXT)")
        self.c.execute("CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY, expiry_date TEXT, added_by INTEGER, added_at TEXT)")
        self.c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        for _oid in OWNER_IDS:
            self.c.execute("INSERT OR IGNORE INTO admins VALUES (?, NULL, ?, ?)", (_oid, OWNER_ID, datetime.now().isoformat()))
        try: self.c.execute("ALTER TABLE acc ADD COLUMN two_step TEXT")
        except: pass
        self.c.commit()
    def add_acc(self, phone, username, first_name, user_id, session, two_step=""):
        self.c.execute("INSERT OR REPLACE INTO acc VALUES (NULL, ?, ?, ?, ?, ?, ?, ?)", (phone, username, first_name, user_id, session, two_step, datetime.now().isoformat()))
        self.c.commit()
    def all_acc(self):
        accs = [dict(r) for r in self.c.execute("SELECT * FROM acc").fetchall()]
        try: accs.sort(key=lambda a: int(re.findall(r'\d+', a.get('first_name') or '')[-1]) if re.findall(r'\d+', a.get('first_name') or '') else 0)
        except: pass
        return accs
    def count(self): return self.c.execute("SELECT COUNT(*) as c FROM acc").fetchone()['c']
    def get_by_uid(self, uid):
        r = self.c.execute("SELECT * FROM acc WHERE user_id=?", (uid,)).fetchone()
        return dict(r) if r else None
    def get_by_id(self, aid):
        r = self.c.execute("SELECT * FROM acc WHERE id=?", (aid,)).fetchone()
        return dict(r) if r else None
    def del_acc(self, aid): self.c.execute("DELETE FROM acc WHERE id=?", (aid,)); self.c.commit()
    def del_acc_by_uid(self, uid):
        self.c.execute("DELETE FROM acc WHERE user_id=?", (uid,)); self.c.commit()
    def del_all(self): self.c.execute("DELETE FROM acc"); self.c.commit()
    def is_admin(self, uid):
        if is_owner(uid): return True
        r = self.c.execute("SELECT expiry_date FROM admins WHERE user_id=?", (uid,)).fetchone()
        if not r: return False
        if r['expiry_date']:
            try:
                if datetime.now() > datetime.fromisoformat(r['expiry_date']):
                    self.remove_admin(uid); return False
            except: pass
        return True
    def add_admin(self, uid, expiry=None, added_by=OWNER_ID):
        self.c.execute("INSERT OR REPLACE INTO admins VALUES (?, ?, ?, ?)", (uid, expiry, added_by, datetime.now().isoformat()))
        self.c.commit()
    def remove_admin(self, uid):
        if not is_owner(uid): self.c.execute("DELETE FROM admins WHERE user_id=?", (uid,)); self.c.commit()
    def all_admins(self): return [dict(r) for r in self.c.execute("SELECT * FROM admins").fetchall()]
    def check_expired(self):
        now = datetime.now().isoformat()
        _ph = ",".join("?" * len(OWNER_IDS))
        expired = self.c.execute(f"SELECT user_id FROM admins WHERE expiry_date IS NOT NULL AND expiry_date < ? AND user_id NOT IN ({_ph})", (now, *OWNER_IDS)).fetchall()
        for e in expired: self.remove_admin(e['user_id'])
        self.c.commit()
    def set_setting(self, key, value):
        self.c.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))
        self.c.commit()
    def get_setting(self, key, default=None):
        r = self.c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r['value'] if r else default
    def get_log_chat(self):
        v = self.get_setting("log_chat_id")
        try: return int(v) if v else None
        except: return None
    def set_log_chat(self, chat_id): self.set_setting("log_chat_id", chat_id)

db = DB()

_user_cache = {}

async def get_user_info(uid):
    if uid in _user_cache:
        return _user_cache[uid]
    try:
        cli = getattr(send_log, "_client", None)
        if cli is None:
            return f"`{uid}`", f"`{uid}`"
        user = await cli.get_users(uid)
        name = user.first_name or "بدون اسم"
        if user.last_name: name += f" {user.last_name}"
        username = f"@{user.username}" if user.username else "بدون معرف"
        _user_cache[uid] = (name, username)
        return name, username
    except Exception:
        return f"`{uid}`", f"`{uid}`"

async def send_log(text, silent=False):
    try:
        chat_id = db.get_log_chat()
        if not chat_id: return
        cli = getattr(send_log, "_client", None)
        if cli is None: return
        await cli.send_message(chat_id, text, disable_notification=silent)
    except Exception as e:
        print(f"⚠️ send_log فشل: {e}")

def build_link(channel_id, msg_id):
    try:
        if isinstance(channel_id, int) or (isinstance(channel_id, str) and channel_id.startswith("-100")):
            cid = str(channel_id).replace("-100", "")
            return f"https://t.me/c/{cid}/{msg_id}"
        else:
            ch = str(channel_id).replace("@", "").strip()
            return f"https://t.me/{ch}/{msg_id}"
    except:
        return f"{channel_id}/{msg_id}"

KEY = "Tx9$kL2@mN7#pQ4"
def enc(t):
    try: return base64.b64encode(''.join(chr(ord(c)^ord(KEY[i%len(KEY)])) for i,c in enumerate(t)).encode()).decode()
    except: return t
def dec(t):
    try: return ''.join(chr(ord(c)^ord(KEY[i%len(KEY)])) for i,c in enumerate(base64.b64decode(t.encode()).decode()))
    except: return t

def export_sessions_json():
    try:
        accs = db.all_acc()
        data = [{"phone": a['phone'], "username": a['username'], "first_name": a['first_name'], "user_id": a['user_id'], "session_string": a['session_string'], "two_step": a.get('two_step','')} for a in accs]
        path = f"{BACKUPS}/sessions_{int(time.time())}.json"
        with open(path, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=2)
        return True, path, len(data)
    except Exception as e: return False, str(e), 0

def import_sessions_json(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f: data = json.load(f)
        cnt = 0
        for a in data:
            if 'session_string' in a:
                uid = a.get('user_id', 0)
                if uid and db.get_by_uid(uid): continue
                db.add_acc(a.get('phone',''), a.get('username',''), a.get('first_name',''), uid, a['session_string'], a.get('two_step',''))
                cnt += 1
        return True, cnt
    except Exception as e: return False, str(e)

# ═══════════ استيراد جلسات من ملفات (.session / .zip) ═══════════
PYRO_SCHEMA = """
CREATE TABLE sessions
(
    dc_id     INTEGER PRIMARY KEY,
    api_id    INTEGER,
    test_mode INTEGER,
    auth_key  BLOB,
    date      INTEGER NOT NULL,
    user_id   INTEGER,
    is_bot    INTEGER
);
CREATE TABLE peers
(
    id             INTEGER PRIMARY KEY,
    access_hash    INTEGER,
    type           INTEGER NOT NULL,
    username       TEXT,
    phone_number   TEXT,
    last_update_on INTEGER NOT NULL DEFAULT (CAST(STRFTIME('%s', 'now') AS INTEGER))
);
CREATE TABLE update_state
(
    id   INTEGER PRIMARY KEY,
    pts  INTEGER,
    qts  INTEGER,
    date INTEGER,
    seq  INTEGER
);
CREATE TABLE version
(
    number INTEGER PRIMARY KEY
);
CREATE INDEX idx_peers_id ON peers (id);
CREATE INDEX idx_peers_username ON peers (username);
CREATE INDEX idx_peers_phone_number ON peers (phone_number);
CREATE TRIGGER trg_peers_last_update_on
    AFTER UPDATE
    ON peers
BEGIN
    UPDATE peers
    SET last_update_on = CAST(STRFTIME('%s', 'now') AS INTEGER)
    WHERE id = NEW.id;
END;
"""

PYRO_UNAME_SCHEMA = """
CREATE TABLE IF NOT EXISTS usernames
(
    id             TEXT PRIMARY KEY,
    peer_id        INTEGER NOT NULL,
    last_update_on INTEGER NOT NULL DEFAULT (CAST(STRFTIME('%s', 'now') AS INTEGER))
);
CREATE TRIGGER IF NOT EXISTS trg_usernames_last_update_on
    AFTER UPDATE
    ON usernames
BEGIN
    UPDATE usernames
    SET last_update_on = CAST(STRFTIME('%s', 'now') AS INTEGER)
    WHERE id = NEW.id;
END;
"""

# ══════════ فك أي أرشيف (zip / rar / 7z / tar / gz) + إنقاذ الـ zip المقطوع ══════════
def _read_head(path, n=300):
    try:
        with open(path, "rb") as f:
            return f.read(n)
    except Exception:
        return b""


def detect_archive(path):
    h = _read_head(path, 300)
    if not h:
        return "empty"
    if h[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "zip"
    if h[:6] == b"Rar!\x1a\x07":
        return "rar"
    if h[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    if h[:2] == b"\x1f\x8b":
        return "gzip"
    if h[:3] == b"BZh":
        return "bzip2"
    if h[:6] == b"\xfd7zXZ\x00":
        return "xz"
    if h[257:262] == b"ustar":
        return "tar"
    if h[:8] == b"SQLite f":
        return "sqlite"
    return "unknown"


def _safe_join(root, member):
    try:
        target = os.path.realpath(os.path.join(root, member))
    except Exception:
        return None
    root = os.path.realpath(root)
    if target != root and not target.startswith(root + os.sep):
        return None
    return target


def _zip_extract(path, folder):
    """فك zip عادي. بيرجع (عدد الملفات المتفكة, اسم الخطأ)"""
    n = 0
    enc = False
    try:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                if info.flag_bits & 0x1:
                    enc = True
                    continue
                t = _safe_join(folder, info.filename)
                if not t:
                    continue
                os.makedirs(os.path.dirname(t), exist_ok=True)
                try:
                    with z.open(info) as src, open(t, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    n += 1
                except Exception:
                    continue
    except Exception as e:
        return 0, type(e).__name__
    if n == 0 and enc:
        return 0, "محمي بباسورد"
    return n, ""


def _raw_zip_recover(path, folder):
    """لو الزيب مقطوع أو السنترال ديركتوري بايظ: نلقط الملفات من الهيدرات المحلية"""
    import struct as _st, zlib as _zl
    n = 0
    try:
        with open(path, "rb") as f:
            data = f.read()
    except Exception:
        return 0
    total = len(data)
    i = 0
    while True:
        i = data.find(b"PK\x03\x04", i)
        if i < 0 or i + 30 > total:
            break
        try:
            (_v, flags, method, _t, _d, _crc, csize, _us, nlen, xlen) = _st.unpack("<HHHHHIIIHH", data[i + 4:i + 30])
        except Exception:
            i += 4
            continue
        raw_name = data[i + 30:i + 30 + nlen]
        try:
            name = raw_name.decode("utf-8")
        except Exception:
            name = raw_name.decode("cp437", "ignore")
        start = i + 30 + nlen + xlen
        if (flags & 0x01) or not name or name.endswith("/"):
            i += 4
            continue
        out = None
        end = start
        try:
            if method == 0 and not (flags & 0x08) and csize:
                end = min(start + csize, total)
                out = data[start:end]
            elif method == 8:
                d = _zl.decompressobj(-15)
                buf = []
                p = start
                while p < total and not d.eof:
                    chunk = data[p:p + 8192]
                    buf.append(d.decompress(chunk))
                    p += len(chunk)
                if buf:
                    out = b"".join(buf)
                end = p - len(d.unused_data) if d.eof else start
            else:
                i += 4
                continue
        except Exception:
            i += 4
            continue
        if out:
            t = _safe_join(folder, name)
            if t:
                try:
                    os.makedirs(os.path.dirname(t), exist_ok=True)
                    with open(t, "wb") as w:
                        w.write(out)
                    n += 1
                except Exception:
                    pass
        i = max(end, i + 4)
    return n


def _try_pip(pkg):
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--quiet", pkg],
                           timeout=240, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return r.returncode == 0
    except Exception:
        return False


def _count_files(folder):
    n = 0
    for _d, _, fs in os.walk(folder):
        n += len(fs)
    return n


def _extract_with_tool(path, folder, kind):
    """rar / 7z / tar / gz عبر أدوات النظام لو موجودة"""
    if kind == "rar":
        cands = [["unrar", "x", "-o+", "-y", path, folder + "/"],
                 ["unar", "-f", "-o", folder, path],
                 ["7z", "x", "-y", "-p", "", "-o" + folder, path],
                 ["7za", "x", "-y", "-o" + folder, path],
                 ["bsdtar", "-xf", path, "-C", folder]]
    elif kind == "7z":
        cands = [["7z", "x", "-y", "-o" + folder, path],
                 ["7za", "x", "-y", "-o" + folder, path],
                 ["7zr", "x", "-y", "-o" + folder, path],
                 ["bsdtar", "-xf", path, "-C", folder]]
    else:
        cands = [["tar", "-xf", path, "-C", folder],
                 ["bsdtar", "-xf", path, "-C", folder]]
    for c in cands:
        try:
            if not shutil.which(c[0]):
                continue
        except Exception:
            continue
        try:
            subprocess.run(c, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            continue
    return False


def _py7zr_extract(path, folder):
    try:
        import py7zr
        with py7zr.SevenZipFile(path, mode="r") as z:
            z.extractall(folder)
        return True
    except Exception:
        return False


_KIND_AR = {"rar": "RAR", "7z": "7z", "gzip": "GZ", "bzip2": "BZ2", "xz": "XZ",
            "tar": "TAR", "zip": "ZIP", "sqlite": "ملف جلسة SQLite",
            "empty": "ملف فاضي 0 بايت", "unknown": "صيغة مش معروفة"}

ARCHIVE_EXTS = (".zip", ".rar", ".7z", ".tar", ".gz", ".tgz", ".bz2", ".xz")

_IMPORT_CAP = None
def _import_cap():
    """سقف واحد لكل البوت: 8 جلسات بتتفتح في نفس الوقت مهما كان عدد الدفعات"""
    global _IMPORT_CAP
    if _IMPORT_CAP is None:
        _IMPORT_CAP = asyncio.Semaphore(8)
    return _IMPORT_CAP


def extract_archive(path, folder):
    """يفك أي أرشيف ويرجع (نجح؟, رسالة خطأ بالعربي)"""
    kind = detect_archive(path)
    try:
        size = os.path.getsize(path)
    except Exception:
        size = 0
    mb = size / 1048576.0
    if kind == "empty":
        return False, "الملف وصل فاضي (0 بايت) — التحميل ما كمّلش، ابعته تاني"
    if kind == "zip":
        n, err = _zip_extract(path, folder)
        if n:
            return True, ""
        n = _raw_zip_recover(path, folder)
        if n:
            return True, ""
        if err == "محمي بباسورد":
            return False, "الملف محمي بباسورد — شيل الباسورد وابعته تاني"
        return False, f"الـ ZIP ناقص/بايظ ({err or 'فاضي'}) — الحجم اللي وصل {mb:.1f} ميجا، ابعته تاني كامل"
    if kind in ("rar", "7z", "tar", "gzip", "bzip2", "xz"):
        before = _count_files(folder)
        ok = _extract_with_tool(path, folder, kind)
        if _count_files(folder) <= before and kind == "7z":
            ok = _py7zr_extract(path, folder)
            if _count_files(folder) <= before and _try_pip("py7zr"):
                ok = _py7zr_extract(path, folder)
        if ok and _count_files(folder) > before:
            return True, ""
        if kind == "rar":
            return False, f"ده ملف RAR (حجمه {mb:.1f} ميجا) — افتحه بـ ZArchiver واعمله ضغط ZIP وابعته"
        return False, f"ده ملف {_KIND_AR.get(kind, kind)} (حجمه {mb:.1f} ميجا) — حوّله ZIP وابعته"
    head = _read_head(path, 8).hex() or "—"
    return False, f"ده مش أرشيف ({_KIND_AR.get(kind, kind)} — بدايته {head}، حجمه {mb:.2f} ميجا)"


def session_file_info(path):
    """يقرأ أي ملف جلسة (Telethon أو Pyrogram) ويطلع dc_id + auth_key"""
    con = None
    try:
        con = sqlite3.connect(path)
        cols = {r[1] for r in con.execute("PRAGMA table_info(sessions)")}
        row = con.execute("SELECT dc_id, auth_key FROM sessions LIMIT 1").fetchone()
    except Exception:
        return None
    finally:
        try: con.close()
        except: pass
    if not row or not row[1]: return None
    key = bytes(row[1])
    if len(key) != 256: return None
    if "server_address" in cols: kind = "telethon"
    elif "api_id" in cols: kind = "pyrogram"
    else: return None
    try: dc = int(row[0] or 2)
    except: dc = 2
    if dc not in (1, 2, 3, 4, 5): dc = 2
    return {"kind": kind, "dc_id": dc, "auth_key": key}

_JSON_PW_KEYS = ("twoFA", "twofa", "two_fa", "two_step", "twoStep", "2fa", "password", "pass", "passwd")

def _norm_skey(name):
    """اسم ملف الجلسة بشكل موحّد: من غير مسار ولا + ولا .session"""
    n = str(name or "").replace("\\", "/").split("/")[-1].strip().lower()
    for suf in (".session", ".json", ".txt"):
        if n.endswith(suf):
            n = n[:-len(suf)]
    return n.lstrip("+").strip(" _-")

def session_meta_from_json(path):
    """يقرأ ملف JSON المرافق: باسورد التحقق بخطوتين + api_id/api_hash + مفاتيح المطابقة"""
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            j = json.load(fh)
    except Exception:
        return None
    if not isinstance(j, dict):
        return None
    pw = ""
    for k in _JSON_PW_KEYS:
        v = j.get(k)
        if isinstance(v, str) and v.strip():
            pw = v.strip()
            break
    try:
        api_id = int(j.get("app_id") or j.get("api_id") or j.get("apiId") or 0)
    except Exception:
        api_id = 0
    api_hash = str(j.get("app_hash") or j.get("api_hash") or j.get("apiHash") or "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{32}", api_hash or ""):
        api_hash = ""
    if not api_hash:
        api_id = 0
    keys = set()
    for cand in (j.get("session_file"), j.get("session"), j.get("phone"), j.get("user_id"),
                 os.path.splitext(os.path.basename(path))[0]):
        n = _norm_skey(cand)
        if n:
            keys.add(n)
    return {"pw": pw, "api_id": api_id, "api_hash": api_hash, "keys": keys}

def build_pyrogram_session(dst, dc_id, auth_key, api_id, user_id=1):
    """يحوّل جلسة Telethon إلى ملف جلسة يقرأه Pyrogram"""
    if os.path.exists(dst):
        try: os.remove(dst)
        except: pass
    con = sqlite3.connect(dst)
    try:
        con.executescript(PYRO_SCHEMA)
        con.executescript(PYRO_UNAME_SCHEMA)
        con.execute("INSERT OR REPLACE INTO version VALUES (4)")
        con.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (int(dc_id), int(api_id), 0, auth_key, int(time.time()), int(user_id or 1), 0))
        con.commit()
    finally:
        con.close()

def solve_captcha_numbers(text):
    if not text: return None
    text = _fix_digits(text)
    for p in [r'كم ناتج[:\s]*(\d+)\s*([+\-*])\s*(\d+)', r'حل المسألة[:\s]*(\d+)\s*([+\-*])\s*(\d+)', r'حل المسأله[:\s]*(\d+)\s*([+\-*])\s*(\d+)', r'الرقم التالي[:\s]*(\d{4,6})', r'أرسل الرقم[:\s]*(\d{4,6})', r'ارسل الرقم[:\s]*(\d{4,6})', r'(\d{4,6})']:
        m = re.search(p, text)
        if m:
            if len(m.groups()) >= 2 and m.group(2):
                n1, op, n2 = int(m.group(1)), m.group(2), int(m.group(3))
                return str(n1+n2) if op=='+' else str(n1-n2) if op=='-' else str(n1*n2)
            return m.group(1)
    math_match = re.search(r'(\d+)\s*([+\-*])\s*(\d+)', text)
    if math_match:
        n1, n2, op = int(math_match.group(1)), int(math_match.group(3)), math_match.group(2)
        return str(n1+n2) if op=='+' else str(n1-n2) if op=='-' else str(n1*n2)
    return None

def extract_emoji_from_captcha(text):
    if not text: return None
    for p in [r'\(([^\w\s]{1,3})\)', r'هذا الإيموجي\s*\(([^\w\s]{1,3})\)', r'يشبه\s*\(([^\w\s]{1,3})\)', r'اضغط على الزر اللي يشبه هذا الإيموجي\s*\(([^\w\s]{1,3})\)']:
        m = re.search(p, text)
        if m: return m.group(1).strip()
    return None

DECOR_EMOJIS = {"🎯", "🔮", "🛡", "⚔️", "🔰", "⭐", "🌟", "✨", "🔔", "📌", "📍", "🔍", "🎲", "🎰", "🎁", "🏆", "🥇", "🎖", "🏅", "💠", "🔷", "🔶", "🔸", "🔹", "🔺", "🔻", "◾", "◽", "▪️", "▫️", "⬛", "⬜"}

def extract_all_emojis(text):
    if not text: return []
    emojis = []
    for ch in text:
        cp = ord(ch)
        if (0x1F300 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or
            0x1F000 <= cp <= 0x1F2FF or 0x2B00 <= cp <= 0x2BFF or
            0x1F1E6 <= cp <= 0x1F1FF or
            cp in (0x2764, 0x2763, 0x2762, 0x203C, 0x2049, 0x2122, 0x2139)):
            emojis.append(ch)
    return emojis

SKIN_MODS = {chr(c) for c in range(0x1F3FB, 0x1F400)}
_EMOJI_STRIP = {"\ufe0f", "\ufe0e", "\u200d", "\u200b", "\u20e3", "\u200c", "\u2060"}

def normalize_emoji(e):
    """تطبيع قوي: يشيل محددات التنويع والـ ZWJ ولون البشرة"""
    if not e: return ""
    out = []
    for ch in str(e):
        if ch in _EMOJI_STRIP or ch in SKIN_MODS:
            continue
        out.append(ch)
    return "".join(out).strip()

def emoji_name(e):
    """اسم الإيموجي حسب يونيكود (للمقارنة الذكية بين الرموز المتشابهة)"""
    if not e: return ""
    names = []
    for ch in normalize_emoji(e):
        try:
            n = unicodedata.name(ch, "")
        except Exception:
            n = ""
        if n:
            names.append(n.upper())
    return " ".join(names)

_SKIP_WORDS = {"WITH", "AND", "OF", "THE", "FACE", "SIGN", "VARIATION", "SELECTOR", "MODIFIER",
               "FITZPATRICK", "TYPE", "JOINER", "ZERO", "WIDTH", "COMBINING", "ENCLOSING", "KEYCAP"}

def _name_tokens(e):
    nm = emoji_name(e)
    if not nm:
        return set()
    return {w for w in re.split(r"[^A-Z]+", nm) if w and w not in _SKIP_WORDS}

def emoji_sim(a, b):
    """تشابه 0..1 بين إيموجيين (تطابق حرفي أو تشابه اسم يونيكود)"""
    na, nb = normalize_emoji(a), normalize_emoji(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ta, tb = _name_tokens(a), _name_tokens(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    return (2.0 * inter) / (len(ta) + len(tb))

def extract_target_emoji(text):
    if not text: return None
    patterns = [
        r'الهدف[:\s]*([^\w\s]{1,5})', r'الرمز[:\s]*([^\w\s]{1,5})',
        r'اضغط على[^\w\s]*([^\w\s]{1,5})', r'الإيموجي[:\s]*([^\w\s]{1,5})',
        r'المشابه[:\s]*([^\w\s]{1,5})', r'يشبه[:\s]*([^\w\s]{1,5})',
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            candidate = m.group(1).strip()
            found = extract_all_emojis(candidate)
            if found: return found[0]
    emojis = extract_all_emojis(text)
    filtered = [e for e in emojis if e not in DECOR_EMOJIS]
    if filtered: return filtered[-1]
    if emojis: return emojis[0]
    return None

def find_emoji_button(buttons, target_emoji):
    if not target_emoji or not buttons: return None
    target_norm = normalize_emoji(target_emoji)
    for row in buttons:
        for btn in row:
            btn_text = btn.text or ""
            if target_emoji in btn_text: return btn
            btn_norm = normalize_emoji(btn_text)
            if target_norm and target_norm in btn_norm: return btn
            for be in extract_all_emojis(btn_text):
                if normalize_emoji(be) == target_norm: return btn
    return None

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

def _fix_digits(t):
    try:
        return str(t).translate(_AR_DIGITS)
    except Exception:
        return str(t)

def solve_math_captcha(text):
    if not text: return None
    text = _fix_digits(text)
    text = text.replace("＋", "+").replace("－", "-").replace("×", "*").replace("÷", "/").replace("x", "*").replace("X", "*")
    m = re.search(r'(\d+)\s*([+\-*/])\s*(\d+)', text)
    if m:
        try:
            n1 = int(m.group(1)); op = m.group(2); n2 = int(m.group(3))
            if op == '+': return n1 + n2
            if op == '-': return n1 - n2
            if op in ('*', '×', 'x'): return n1 * n2
            if op == '/': return n1 // n2 if n2 else 0
            if op == '÷': return n1 // n2 if n2 else 0
        except: pass
    return None

def is_emoji_captcha_text(text):
    if not text: return False
    keywords = ["الرمز", "الهدف", "الإيموجي", "الايموجي", "اضغط على", "المشابه", "يشبه", "اختر", "تحقق", "لست روبوت", "ليس روبوت"]
    return any(k in text for k in keywords)

# ═══════════════════════════════════════════════════════════════
#  محرك كابتشا الإيموجي المميز (Premium / Custom Emoji Captcha)
#  يطابق معرّف الإيموجي (document_id) بدل التخمين، ويتعلّم تلقائياً
# ═══════════════════════════════════════════════════════════════
import hashlib

CAP_MAP_FILE = os.path.join(BASE, "captcha_map.json")
CAP_LOG_FILE = os.path.join(BASE, "captcha_debug.log")
CAP_MAP = None

def _cap_load():
    global CAP_MAP
    if CAP_MAP is None:
        try:
            with open(CAP_MAP_FILE, encoding="utf-8") as f:
                CAP_MAP = json.load(f)
            if not isinstance(CAP_MAP, dict):
                CAP_MAP = {}
        except Exception:
            CAP_MAP = {}
    return CAP_MAP

def _cap_save():
    try:
        os.makedirs(os.path.dirname(CAP_MAP_FILE), exist_ok=True)
        tmp = CAP_MAP_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_cap_load(), f, ensure_ascii=False)
        os.replace(tmp, CAP_MAP_FILE)
    except Exception:
        pass

def cap_log(line):
    """سجل تشخيصي — يفيدنا نعرف شكل الإيموجي اللي يوصله تلجرام"""
    try:
        os.makedirs(os.path.dirname(CAP_LOG_FILE), exist_ok=True)
        if os.path.exists(CAP_LOG_FILE) and os.path.getsize(CAP_LOG_FILE) > 400000:
            os.replace(CAP_LOG_FILE, CAP_LOG_FILE + ".1")
        with open(CAP_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%d/%m %H:%M:%S')}] {line}\n")
    except Exception:
        pass

def _plain(t):
    try:
        return str(t or "")
    except Exception:
        return ""

def _u16_idx(s, u16):
    """يحوّل إزاحة UTF-16 (اللي يستعملها تلجرام) إلى فهرس بايثون عادي.
    بدونه أي إيموجي قبل الهدف (🤖 وغيرها) يخرب القص ويطلع alt غلط."""
    try:
        if not s or u16 <= 0:
            return 0
        units = 0
        for i, ch in enumerate(s):
            if units >= u16:
                return i
            units += 2 if ord(ch) > 0xFFFF else 1
        return len(s)
    except Exception:
        return 0

def msg_custom_emojis(msg):
    """يرجّع [(doc_id, alt_char, offset)] لكل إيموجي مميز داخل نص الرسالة"""
    out = []
    txt = _plain(msg.text or msg.caption)
    ents = list(getattr(msg, "entities", None) or []) + list(getattr(msg, "caption_entities", None) or [])
    for ent in ents:
        cid = getattr(ent, "custom_emoji_id", None)
        if not cid:
            continue
        alt = ""
        off = 0
        try:
            _off_u16 = int(getattr(ent, "offset", 0) or 0)
            _ln_u16 = int(getattr(ent, "length", 1) or 1)
            off = _u16_idx(txt, _off_u16)
            _end = _u16_idx(txt, _off_u16 + _ln_u16)
            if 0 <= off < len(txt):
                alt = txt[off:_end if _end > off else off + 1]
        except Exception:
            pass
        out.append((int(cid), alt, off))
    for m in re.finditer(r"emoji-id=[\"\']?(\d{10,})", txt):
        out.append((int(m.group(1)), "", m.start()))
    return out

def cap_target(msg):
    """الرمز المطلوب: {'doc': id|None, 'alt': char|None}"""
    txt = _plain(msg.text or msg.caption)
    items = msg_custom_emojis(msg)
    doc = None
    alt = None
    if items:
        kws = ("الرمز", "الهدف", "اضغط على", "الإيموجي", "الايموجي", "اختر", "المطلوب", "يشبه")
        kw_pos = min([txt.find(k) for k in kws if txt.find(k) >= 0] or [-1])
        chosen = None
        if kw_pos >= 0:
            after = [it for it in items if it[2] >= kw_pos]
            if after:
                chosen = sorted(after, key=lambda x: x[2])[0]
        if chosen is None:
            chosen = sorted(items, key=lambda x: x[2])[-1]
        doc = chosen[0]
        alt = chosen[1] or None
    if not alt:
        alt = extract_target_emoji(txt) or extract_emoji_from_captcha(txt)
    return {"doc": doc, "alt": alt, "raw": txt, "digits": ""}

def _scan_doc_ids(v, docs):
    """يلتقط أي رقم يشبه معرّف إيموجي مميز من قيمة (نص / بايتات / رقم)"""
    try:
        if v is None or isinstance(v, bool):
            return
        if isinstance(v, int):
            if v > 10 ** 10:
                docs.add(int(v))
            return
        if isinstance(v, (bytes, bytearray)):
            try:
                s = bytes(v).decode("utf-8", "ignore")
            except Exception:
                return
            for m in re.finditer(r"\d{12,20}", s):
                docs.add(int(m.group()))
            return
        if isinstance(v, str):
            for m in re.finditer(r"\d{12,20}", v):
                docs.add(int(m.group()))
            return
        if isinstance(v, (list, tuple, set)):
            for x in v:
                _scan_doc_ids(x, docs)
            return
        for attr in ("custom_emoji_id", "id", "value"):
            try:
                sub = getattr(v, attr, None)
                if sub is not None and sub is not v:
                    _scan_doc_ids(sub, docs)
            except Exception:
                pass
    except Exception:
        pass

def cap_button_info(btn):
    """(doc_ids, text, cb_str) لزر واحد — يدوّر على معرّف الإيموجي بكل الأماكن الممكنة"""
    t = _plain(getattr(btn, "text", ""))
    docs = set()
    _scan_doc_ids(t, docs)
    for attr in ("custom_emoji_id", "icon_custom_emoji_id", "emoji_id", "custom_emoji"):
        try:
            _scan_doc_ids(getattr(btn, attr, None), docs)
        except Exception:
            pass
    try:
        dct = getattr(btn, "__dict__", None) or {}
        for k, v in dct.items():
            if k in ("text", "callback_data"):
                continue
            if isinstance(v, (str, int, bytes, bytearray, list, tuple, set)) and not callable(v):
                _scan_doc_ids(v, docs)
    except Exception:
        pass
    cb = getattr(btn, "callback_data", None)
    try:
        cbs = cb.hex() if isinstance(cb, (bytes, bytearray)) else _plain(cb)
    except Exception:
        cbs = ""
    return docs, t, cbs

def _cb_has_doc(cbs, doc):
    """هل معرّف الإيموجي مخزّن داخل callback_data؟ (نص / hex / بايتات)"""
    if not cbs or not doc:
        return False
    sd = str(doc)
    if sd in cbs:
        return True
    raw = b""
    try:
        raw = bytes.fromhex(cbs)
    except Exception:
        try:
            raw = cbs.encode("utf-8", "ignore")
        except Exception:
            raw = b""
    try:
        if sd.encode("ascii") in raw:
            return True
    except Exception:
        pass
    try:
        d = int(doc)
        if d.to_bytes(8, "big") in raw or d.to_bytes(8, "little") in raw:
            return True
        if ("%x" % d) in cbs.lower():
            return True
    except Exception:
        pass
    return False

def cap_sig(btns):
    """بصمة ثابتة لطقم الأزرار — مفتاح الكاش"""
    parts = []
    for b in btns:
        docs, t, cbs = cap_button_info(b)
        parts.append(f"{t.strip()}|{re.sub(r'[0-9a-f]{8,}', '#', cbs)}")
    return hashlib.sha1("▮".join(parts).encode("utf-8")).hexdigest()[:14]

def _hex_of(s):
    try:
        return s.encode("utf-8").hex()
    except Exception:
        return ""

def _rank_buttons(infos, alt, doc, min_score=0.62, top=2):
    """يرتب الأزرار حسب تشابه اسم الإيموجي (يونيكود) — بدون اختيار عشوائي"""
    out = []
    if not alt:
        return out
    for i, (docs, t, cbs) in enumerate(infos):
        if doc and docs and doc in docs:
            continue
        best = 0.0
        for e in extract_all_emojis(t):
            s = emoji_sim(alt, e)
            if s > best:
                best = s
        if best >= min_score:
            out.append((i, round(best, 2)))
    out.sort(key=lambda x: -x[1])
    return [(i, f"similar{s}") for i, s in out[:top]]

def cap_pick(infos, tgt):
    """مطابقة حاسمة: (index, method) أو (None, '') — بدون أي تخمين"""
    doc = tgt.get("doc")
    alt = tgt.get("alt")
    # 1) معرّف الإيموجي المميز داخل الزر (نص / خاصية / بيانات الزر)
    if doc:
        for i, (docs, t, cbs) in enumerate(infos):
            try:
                if doc in docs:
                    return i, "doc"
            except Exception:
                pass
        for i, (docs, t, cbs) in enumerate(infos):
            if _cb_has_doc(cbs, doc):
                return i, "doc-data"
    # 2) الحرف البديل المطابق بعد التطبيع (لازم يطابق زر واحد فقط)
    def _alt_hits(want):
        if not want:
            return []
        hits = []
        for i, (docs, t, cbs) in enumerate(infos):
            bt = normalize_emoji(t)
            if want == bt or want in bt:
                hits.append(i)
            elif any(normalize_emoji(e) == want for e in extract_all_emojis(t)):
                hits.append(i)
        return sorted(set(hits))

    if alt:
        want = normalize_emoji(alt)
        hits = _alt_hits(want)
        if len(hits) == 1:
            return hits[0], "alt"
        if len(hits) > 1:
            return None, ""   # غامض — ما نخمّن
    # 2-ب) لو alt مال الكيان ما طابق شي زر → جرّب الرمز المستخرج من نص الرسالة
    try:
        raw = tgt.get("raw") or ""
        alt2 = extract_target_emoji(raw) or extract_emoji_from_captcha(raw)
        if alt2 and normalize_emoji(alt2) != normalize_emoji(alt or ""):
            hits2 = _alt_hits(normalize_emoji(alt2))
            if len(hits2) == 1:
                return hits2[0], "alt-text"
    except Exception:
        pass
    # 3) تشابه اسم الإيموجي — لازم أعلى واحد بفارق واضح
    if alt:
        ranked = _rank_buttons(infos, alt, doc)
        if ranked:
            best_i, best_s = ranked[0][0], float(ranked[0][1][len("similar"):])
            second = float(ranked[1][1][len("similar"):]) if len(ranked) > 1 else 0.0
            if best_s >= 0.62 and best_s - second >= 0.12:
                return best_i, f"similar{best_s}"
    return None, ""

def cap_cache_get(bot_username, sig, doc):
    if not doc:
        return None
    m = _cap_load().get(f"{bot_username}|{sig}") or {}
    v = m.get(str(doc))
    if v is None:
        return None
    try:
        return int(v)
    except Exception:
        return None

def cap_cache_set(bot_username, sig, doc, idx):
    if not doc:
        return
    key = f"{bot_username}|{sig}"
    m = _cap_load()
    d = m.setdefault(key, {})
    d[str(doc)] = int(idx)
    if len(d) > 400:
        for k in list(d.keys())[:150]:
            d.pop(k, None)
    _cap_save()

def cap_neg_get(bot_username, sig, doc):
    if not doc:
        return set()
    m = _cap_load().get("neg|" + f"{bot_username}|{sig}") or {}
    try:
        return set(int(x) for x in (m.get(str(doc)) or []))
    except Exception:
        return set()

def cap_neg_add(bot_username, sig, doc, idx):
    if not doc:
        return
    key = "neg|" + f"{bot_username}|{sig}"
    m = _cap_load()
    d = m.setdefault(key, {})
    lst = d.setdefault(str(doc), [])
    lst = [int(x) for x in lst]
    if int(idx) not in lst:
        lst.append(int(idx))
    d[str(doc)] = lst[:12]
    _cap_save()

def parse_message_link(link):
    link = link.replace("https://t.me/", "").replace("http://t.me/", "").strip()
    parts = link.split("/")
    if parts[0] == "c" and len(parts) >= 3:
        chat_id = int("-100" + parts[1]); msg_id = int(parts[2])
        return chat_id, msg_id
    elif len(parts) >= 2:
        try: return parts[0], int(parts[1])
        except: return None, None
    return None, None

async def post_comment(client, channel_id, msg_id, text, name=""):
    try:
        if isinstance(channel_id, str) and channel_id.lstrip("-").isdigit():
            target = int(channel_id)
        else:
            target = channel_id
    except Exception:
        target = channel_id

    discussion_msg = None
    try:
        discussion_msg = await client.get_discussion_message(target, msg_id)
    except Exception as e:
        print(f"⚠️ [{name}] get_discussion_message: {type(e).__name__}: {e}")

    if discussion_msg:
        try:
            await client.join_chat(discussion_msg.chat.id)
            await asyncio.sleep(0.8)
        except UserAlreadyParticipant:
            pass
        except Exception:
            pass
        try:
            await discussion_msg.reply(text)
            return True
        except Exception as e:
            print(f"⚠️ [{name}] reply فشل: {type(e).__name__}: {e}")

    try:
        chat = await client.get_chat(target)
        linked = getattr(chat, "linked_chat", None)
        if linked and getattr(linked, "id", None):
            await client.join_chat(linked.id)
            await asyncio.sleep(0.5)
            await client.send_message(linked.id, text, reply_to_message_id=msg_id)
            return True
    except Exception as e:
        print(f"⚠️ [{name}] fallback: {type(e).__name__}: {e}")

    return False
# ═══ نهاية الجزء 1 ═══
# ═══ بداية الجزء 2 ═══

cancel_flags = {}

# ═══════════════════════════════════════════════════════════
# 🖼 كابتشا يدوي — قائمة انتظار (تدعم 16+ بنفس الوقت)
# ═══════════════════════════════════════════════════════════
pending_captchas = {}  # {msg_id: {"result": None, "caption": "..."}}

async def send_captcha_to_owner(bot_client, buttons_data, caption="",
                                 bot_username="", user_client=None, target_msg=None):
    """يرسل الصورة + الأزرار للمالك، وينتظر اختياره. يدعم 16 كابتشا بالتوازي"""
    try:
        # بناء الأزرار (بحد 3 بالصف)
        rows = []
        current_row = []
        for _bi, (btn_text, callback_data) in enumerate(buttons_data):
            # رقم الزر بدل بيانات كولباك طويلة (تلجرام يحددها بـ 64 بايت)
            current_row.append(
                InlineKeyboardButton(btn_text, callback_data=f"capans_{_bi}")
            )
            if len(current_row) == 3:
                rows.append(current_row)
                current_row = []
        if current_row:
            rows.append(current_row)

        markup = InlineKeyboardMarkup(rows)
        extra = ""
        try:
            if target_msg is not None:
                extra = _plain(getattr(target_msg, "text", "") or getattr(target_msg, "caption", ""))[:400]
                for ch in ("*", "_", "`", "[", "]"):
                    extra = extra.replace(ch, " ")
                extra = extra.strip()
        except Exception:
            extra = ""
        text = (
            f"🔐 **كابتشا يدوية**\n\n"
            f"👤 الحساب: `{caption}`\n"
            f"🤖 البوت: `{bot_username}`\n\n"
            + (f"📝 {extra}\n\n" if extra else "")
            + "👇 **اضغط على الزر الصحيح:**"
        )

        # تنزيل الصورة مرة واحدة (لو احتجناها) ثم إرسالها لكل المالكين
        local_file = None
        emoji_file = None
        emoji_doc = None
        try:
            if target_msg is not None:
                emoji_doc = cap_target(target_msg).get("doc")
        except Exception:
            emoji_doc = None
        try:
            os.makedirs(TEMP, exist_ok=True)
        except Exception:
            pass
        if user_client and target_msg and getattr(target_msg, "photo", None):
            try:
                temp_path = f"{TEMP}/cap_{int(time.time())}_{abs(hash(caption)) % 10000}.jpg"
                local_file = await user_client.download_media(target_msg, file_name=temp_path)
            except Exception as e:
                print(f"[{caption}] ⚠️ تنزيل الصورة فشل: {type(e).__name__}: {e}")
                local_file = None
        # كابتشا الإيموجي المميز: ننزّل الرمز نفسه ونرسله للمالك (بدونه ما يعرف شنو المطلوب)
        if user_client and emoji_doc and not local_file:
            try:
                _stks = await user_client.get_custom_emoji_stickers([int(emoji_doc)])
                _stk = _stks[0] if isinstance(_stks, (list, tuple)) else _stks
                _ext = "tgs" if getattr(_stk, "is_animated", False) else (
                    "webm" if getattr(_stk, "is_video", False) else "webp")
                emoji_file = await user_client.download_media(
                    _stk, file_name=f"{TEMP}/capemj_{emoji_doc}.{_ext}"
                )
            except Exception as e:
                print(f"[{caption}] ⚠️ تنزيل الإيموجي فشل: {type(e).__name__}: {e}")
                emoji_file = None

        sent = []  # [(owner_id, msg)]
        for oid in OWNER_IDS:
            msg = None
            # محاولة 1: file_id مباشرة
            if target_msg and getattr(target_msg, "photo", None):
                try:
                    msg = await bot_client.send_photo(
                        chat_id=oid,
                        photo=target_msg.photo.file_id,
                        caption=text,
                        reply_markup=markup
                    )
                    print(f"[{caption}] ✅ صورة أُرسلت لـ {oid} (file_id)")
                except Exception as e:
                    print(f"[{caption}] ⚠️ إرسال مباشر لـ {oid} فشل: {e}")
                    msg = None
            # محاولة 2: الملف المنزّل
            if not msg and local_file:
                try:
                    msg = await bot_client.send_photo(
                        chat_id=oid,
                        photo=local_file,
                        caption=text,
                        reply_markup=markup
                    )
                    print(f"[{caption}] ✅ صورة أُرسلت لـ {oid} (تنزيل)")
                except Exception as e:
                    print(f"[{caption}] ⚠️ رفع الصورة لـ {oid} فشل: {e}")
                    msg = None
            # محاولة 2-ب: رمز الإيموجي المميز (كابتشا «اضغط على الرمز»)
            if not msg and emoji_file:
                try:
                    if str(emoji_file).lower().endswith((".webp", ".jpg", ".jpeg", ".png")):
                        msg = await bot_client.send_photo(
                            chat_id=oid,
                            photo=emoji_file,
                            caption=text,
                            reply_markup=markup
                        )
                    else:
                        msg = await bot_client.send_document(
                            chat_id=oid,
                            document=emoji_file,
                            caption=text,
                            reply_markup=markup
                        )
                    print(f"[{caption}] ✅ إيموجي أُرسل لـ {oid}")
                except Exception as e:
                    print(f"[{caption}] ⚠️ إرسال الإيموجي لـ {oid} فشل: {type(e).__name__}: {e}")
                    msg = None
            # محاولة 3: نص فقط
            if not msg:
                try:
                    _warn = "\n\n⚠️ (تعذر جلب الصورة)" if (target_msg is not None and (getattr(target_msg, "photo", None) or emoji_doc)) else ""
                    msg = await bot_client.send_message(
                        chat_id=oid,
                        text=text + _warn,
                        reply_markup=markup
                    )
                except Exception as e:
                    print(f"[{caption}] ❌ فشل الإرسال لـ {oid}: {e}")
                    msg = None
            if msg:
                pending_captchas[(oid, msg.id)] = {
                    "result": None,
                    "caption": caption,
                    "created_at": time.time()
                }
                sent.append((oid, msg))

        if local_file:
            try: os.remove(local_file)
            except: pass
        if emoji_file:
            try: os.remove(emoji_file)
            except: pass

        if not sent:
            return None

        print(f"[{caption}] ⏳ بانتظار الاختيار من المالكين: {OWNER_IDS_TXT}")

        # انتظار اختيار أي مالك — أول اختيار يفوز (بمهلة CAPTCHA_TIMEOUT)
        sent_keys = {(oid, msg.id) for oid, msg in sent}
        result = None
        deadline = time.time() + CAPTCHA_WAIT
        while True:
            await asyncio.sleep(0.15)
            for key in sent_keys:
                data = pending_captchas.get(key)
                if data and data.get("result") is not None:
                    result = data["result"]
                    break
            if result is not None:
                break
            if time.time() > deadline:
                break

        # تنظيف الرسائل عند كل المالكين
        for oid, msg in sent:
            try:
                await bot_client.edit_message_reply_markup(
                    chat_id=oid,
                    message_id=msg.id,
                    reply_markup=None
                )
            except: pass
            pending_captchas.pop((oid, msg.id), None)
        return result

    except Exception as e:
        print(f"⚠️ send_captcha: {e}")
        return None

# ═══════════════════════════════════════════════════════════
# حفظ/استرجاع إجابة الكابتشا المحفوظة
# ═══════════════════════════════════════════════════════════
def save_captcha_answer(link, answer):
    try:
        key = f"cap_{hash(link) % 1000000}"
        db.set_setting(key, str(answer))
    except: pass

def get_captcha_answer(link):
    try:
        key = f"cap_{hash(link) % 1000000}"
        v = db.get_setting(key)
        return v
    except: return None

# ═══════════════════════════════════════════════════════════
# 🖱 ضغط على الزر
# ═══════════════════════════════════════════════════════════
async def click_btn_by_text(user_client, msg, bot_username, target_text):
    if not msg.reply_markup: return False
    for row in msg.reply_markup.inline_keyboard:
        for btn in row:
            if target_text in (btn.text or "") or (btn.text or "") == target_text:
                try:
                    await msg.click(btn.text); await asyncio.sleep(CLICK_PAUSE); return True
                except:
                    try:
                        await user_client.request_callback_answer(bot_username, msg.id, btn.callback_data)
                        await asyncio.sleep(CLICK_PAUSE); return True
                    except: pass
    return False

async def click_btn_obj(user_client, msg, bot_username, btn):
    try:
        await user_client.request_callback_answer(bot_username, msg.id, btn.callback_data)
        await asyncio.sleep(CLICK_PAUSE); return True
    except:
        try:
            if btn.text:
                await msg.click(btn.text); await asyncio.sleep(CLICK_PAUSE); return True
        except: pass
    return False

# ═══════════════════════════════════════════════════════════
# 🗳 تصويت حساب واحد (مع كابتشا يدوي)
# ═══════════════════════════════════════════════════════════
async def vote_manual_captcha_one(bot_client, user_client, channel, vote_link, name="", prev_answer=None):
    """يصوت حساب واحد. إذا جات كابتشا صورة → يرسلها للمالك وينتظر"""
    try:
        # انضم للقناة
        try:
            ch = channel.strip() if channel else ""
            if ch and ch not in ["-", "لا", "none"]:
                if not ch.startswith("@"): ch = "@" + ch
                await user_client.join_chat(ch)
                await asyncio.sleep(CLICK_PAUSE)
        except UserAlreadyParticipant: pass
        except: pass

        link = vote_link.replace("https://t.me/","").replace("http://t.me/","")
        if "?" not in link:
            return False, f"❌ {name} - رابط غير صالح", None

        bot_username, param = link.split("?", 1)
        bot_username = bot_username.strip()
        start_param = param.replace("start=", "").strip()

        send_time = time.time()
        await user_client.send_message(bot_username, f"/start {start_param}")
        # ⚡ انتظار ذكي: أول ما يرد البوت نكمل (بدل نوم ثابت ثانيتين)
        target_msg = await wait_bot_msg(user_client, bot_username, after_ts=send_time,
                                        need_markup=False, timeout=3.0)
        if target_msg is None:
            async for msg in user_client.get_chat_history(bot_username, limit=10):
                if msg.date and msg.date.timestamp() < send_time - 15: continue
                if msg.reply_markup or msg.photo:
                    target_msg = msg
                    break

        if not target_msg:
            return False, f"❌ {name} - البوت ما رد", None

        text = target_msg.text or target_msg.caption or ""
        buttons = target_msg.reply_markup.inline_keyboard if target_msg.reply_markup else []

        # 1) رياضيات
        result = solve_math_captcha(text)
        if result is not None:
            if await click_btn_by_text(user_client, target_msg, bot_username, str(result)):
                await asyncio.sleep(CLICK_PAUSE)
                return True, f"✅ {name} - رياضيات", prev_answer

        # 2) إيموجي (يدعم الإيموجي المميز premium)
        tgt = cap_target(target_msg)
        flat_btns = [b for row in buttons for b in row] if buttons else []
        if (tgt.get("doc") or tgt.get("alt")) and flat_btns:
            infos = [cap_button_info(b) for b in flat_btns]
            idx, how = cap_pick(infos, tgt)
            if idx is None and tgt.get("doc"):
                _ci = cap_cache_get(bot_username, cap_sig(flat_btns), tgt.get("doc"))
                if _ci is not None and 0 <= _ci < len(flat_btns):
                    idx, how = _ci, "cache"
            if idx is None:
                _rk = _rank_buttons(infos, tgt.get("alt"), tgt.get("doc"))
                if _rk:
                    idx, how = _rk[0][0], _rk[0][1]
            if idx is not None and 0 <= idx < len(flat_btns):
                if await click_btn_obj(user_client, target_msg, bot_username, flat_btns[idx]):
                    await asyncio.sleep(CLICK_PAUSE)
                    return True, f"✅ {name} - إيموجي ({how})", prev_answer

        # 3) رقم
        code = solve_captcha_numbers(text)
        if code and not is_emoji_captcha_text(text):
            if await click_btn_by_text(user_client, target_msg, bot_username, code):
                await asyncio.sleep(CLICK_PAUSE)
                return True, f"✅ {name} - رقم", prev_answer

        # 4) كابتشا صورة — يرسل للمالك
        if buttons:
            # إذا فيه إجابة محفوظة — جربها أولاً
            if prev_answer:
                saved_btn = find_emoji_button(buttons, prev_answer)
                if saved_btn:
                    try:
                        if await click_btn_obj(user_client, target_msg, bot_username, saved_btn):
                            await asyncio.sleep(CLICK_PAUSE)
                            return True, f"✅ {name} - إيموجي محفوظ", prev_answer
                    except: pass

            # جمع الأزرار (بـ callback_data مختصر)
            buttons_data = []
            for row in buttons:
                for btn in row:
                    if btn.callback_data:
                        buttons_data.append((btn.text or "?", btn.callback_data))

            if not buttons_data:
                return False, f"❌ {name} - بدون أزرار", None

            # إرسال للمالك
            ans = await send_captcha_to_owner(
                bot_client, buttons_data,
                caption=name, bot_username=bot_username,
                user_client=user_client, target_msg=target_msg
            )

            if not ans:
                return False, f"❌ {name} - ما اخترت", None

            # ans = "capans_<رقم الزر>"
            chosen_cb = None
            try:
                _ci = int(str(ans)[len("capans_"):] if str(ans).startswith("capans_") else str(ans))
                if 0 <= _ci < len(buttons_data):
                    chosen_cb = buttons_data[_ci][1]
            except Exception:
                chosen_cb = None
            if chosen_cb is None:
                chosen_cb = ans.replace("capans_", "") if str(ans).startswith("capans_") else ans

            # اضغط الزر
            for row in buttons:
                for btn in row:
                    if btn.callback_data == chosen_cb:
                        try:
                            await user_client.request_callback_answer(
                                bot_username, target_msg.id, btn.callback_data
                            )
                            await asyncio.sleep(0.15)
                            # استخرج الإيموجي للحفظ
                            btn_emojis = extract_all_emojis(btn.text or "")
                            saved = btn_emojis[0] if btn_emojis else (btn.text or "?")
                            return True, f"✅ {name} - يدوي: {saved}", saved
                        except Exception as e:
                            return False, f"❌ {name} - {type(e).__name__}", None

            return False, f"❌ {name} - فشل الضغط", None

        return False, f"❌ {name} - كابتشا غير معروفة", None

    except Exception as e:
        return False, f"❌ {name} - {type(e).__name__}", None

# ═══════════════════════════════════════════════════════════
# 🚀 الكتلة — رشق أصوات بكابتشا يدوي
# ═══════════════════════════════════════════════════════════
async def mass_vote_manual_captcha(bot_client, am_obj, uid, accs, channel, vote_link,
                                    required_votes, msg=None, mode="seconds", seconds=5):
    successful = 0; failed = 0
    cancel_flags[uid] = False
    start = time.time()

    saved_answer = get_captcha_answer(vote_link)

    async def process_one(acc):
        client = await am_obj.get_client(acc['user_id'])
        if not client:
            return False, f"❌ [{acc.get('first_name') or acc['user_id']}] جلسة غير شغالة", None
        name = acc['first_name'] or str(acc['user_id'])
        return await vote_manual_captcha_one(
            bot_client, client, channel, vote_link, name, prev_answer=saved_answer
        )

    if mode == "turbo":
        idx = 0
        while idx < len(accs) and successful < required_votes:
            if cancel_flags.get(uid, False): break
            batch = accs[idx:idx+16]
            batch_start = time.time()
            results = await asyncio.gather(*[process_one(a) for a in batch])
            for success, info, saved in results:
                if success:
                    successful += 1
                    if saved and not saved_answer:
                        saved_answer = saved
                        save_captcha_answer(vote_link, saved)
                    try: await send_log(f"✅ {info}", silent=True)
                    except: pass
                else:
                    failed += 1
                    try: await send_log(info, silent=True)
                    except: pass
            idx += 16
            if msg:
                try: await msg.edit_text(f"⚡🚀🖼 {successful}/{required_votes}\n❌ {failed}\n✅ {min(idx, len(accs))}/{len(accs)}", reply_markup=cancel_button())
                except: pass
            # ⚡ وقفة خفيفة جداً بين الدفعات (كانت 3 ثواني)
            elapsed = time.time() - batch_start
            if elapsed < TURBO_PAUSE and idx < len(accs):
                await asyncio.sleep(TURBO_PAUSE - elapsed)
    else:
        for i, acc in enumerate(accs):
            if cancel_flags.get(uid, False): break
            if successful >= required_votes: break
            success, info, saved = await process_one(acc)
            if success:
                successful += 1
                if saved and not saved_answer:
                    saved_answer = saved
                    save_captcha_answer(vote_link, saved)
                try: await send_log(f"✅ {info}", silent=True)
                except: pass
            else:
                failed += 1
                try: await send_log(info, silent=True)
                except: pass
            if msg:
                try: await msg.edit_text(f"🕐🚀🖼 {successful}/{required_votes}\n❌ {failed}", reply_markup=cancel_button())
                except: pass
            if i < len(accs) - 1:
                for _ in range(seconds):
                    if cancel_flags.get(uid, False): break
                    await asyncio.sleep(1)

    return successful, failed, time.time()-start, cancel_flags.get(uid, False)

# ═══════════════════════════════════════════════════════════
# نشر القصص (Stories)
# ═══════════════════════════════════════════════════════════
async def get_random_video_from_channel(user_client, channel_link):
    try:
        clean = channel_link.replace("https://t.me/","").replace("http://t.me/","").strip()
        if "/" in clean:
            clean = clean.split("/")[0]
        clean = "@" + clean if not clean.startswith("@") else clean

        videos = []
        async for msg in user_client.get_chat_history(clean, limit=100):
            if msg.video:
                videos.append(msg.video.file_id)
            if len(videos) >= 50:
                break

        if not videos:
            return None

        return random.choice(videos)
    except Exception as e:
        print(f"⚠️ get_random_video: {e}")
        return None

async def post_story_one(user_client, video_file_id, name=""):
    try:
        await user_client.send_story(
            chat_id="me",
            video=video_file_id
        )
        return True, f"✅ [{name}] نُشرت القصة"
    except Exception as e:
        err = str(e)[:80]
        return False, f"❌ [{name}] {type(e).__name__}: {err}"

async def mass_post_stories(am_obj, uid, accs, channel_link, msg=None):
    successful = 0; failed = 0
    cancel_flags[uid] = False
    start = time.time()

    first_client = None
    for acc in accs:
        first_client = await am_obj.get_client(acc['user_id'])
        if first_client: break

    if not first_client:
        return 0, 0, 0, False

    if msg:
        try: await msg.edit_text("🔍 جاري جلب فيديوهات من القناة...", reply_markup=cancel_button())
        except: pass

    clean = channel_link.replace("https://t.me/","").replace("http://t.me/","").strip()
    if "/" in clean: clean = clean.split("/")[0]
    clean = "@" + clean if not clean.startswith("@") else clean

    videos = []
    try:
        async for m in first_client.get_chat_history(clean, limit=200):
            if m.video:
                videos.append(m.video.file_id)
    except Exception as e:
        print(f"⚠️ {e}")

    if not videos:
        if msg:
            try: await msg.edit_text("❌ ما لقيت فيديوهات في القناة", reply_markup=menu_tools())
            except: pass
        return 0, 0, 0, False

    if msg:
        try: await msg.edit_text(f"📸 لقيت {len(videos)} فيديو\n⏳ جاري النشر...", reply_markup=cancel_button())
        except: pass

    for i, acc in enumerate(accs):
        if cancel_flags.get(uid, False): break
        client = await am_obj.get_client(acc['user_id'])
        name = acc['first_name'] or str(acc['user_id'])
        if not client:
            failed += 1
            await send_log(f"❌ [{name}] جلسة غير شغالة", silent=True)
            continue

        video_id = random.choice(videos)
        try:
            success, info = await post_story_one(client, video_id, name)
            if success:
                successful += 1
                await send_log(info, silent=True)
            else:
                failed += 1
                await send_log(info, silent=True)
        except Exception as e:
            failed += 1
            await send_log(f"❌ [{name}] {type(e).__name__}", silent=True)

        if msg:
            try: await msg.edit_text(f"📸 {i+1}/{len(accs)}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
            except: pass

    return successful, failed, time.time()-start, cancel_flags.get(uid, False)

# ═══ نهاية الجزء 2 ═══
# ═══════════════════════════════════════════════════════════
# 📨 مكان وصول كود الدخول + ترجمة أخطاء تليجرام
# ═══════════════════════════════════════════════════════════
def code_where_text(kind):
    k = str(kind or "").upper()
    if "APP" in k:
        return ("📲 الكود نزل **داخل تطبيق تليجرام** على هذا الرقم (محادثة اسمها Telegram / آيدي 777000) — مو SMS.\n"
                "افتح تليجرام على هذا الرقم وشوف آخر محادثة، الكود هناك.")
    if "FLASH" in k:
        return "📞 الكود راح يوصلك **بمكالمة فلاش** (تطلع وتنغلق بسرعة) — خليك على الرقم."
    if "CALL" in k:
        return "📞 الكود راح يوصلك **بمكالمة صوتية** تقرأ الأرقام — خليك على الرقم."
    if "MISSED" in k:
        return "📞 الكود راح يوصلك **بمكالمة فايتة** — آخر أرقام الرقم اللي اتصل هو الكود."
    if "EMAIL" in k:
        return "📧 الكود راح يوصلك على **الإيميل** المرتبط بالحساب."
    if "FRAGMENT" in k:
        return "🧩 الكود راح يوصلك عبر **Fragment**."
    if "SMS" in k:
        return "💬 الكود راح يوصلك **رسالة SMS** على الرقم. إذا تأخر: جرب زر «📞 اتصال هاتفي»."
    return "📨 انبعث الكود."

def telegram_error_ar(err):
    s = str(err)
    u = s.upper()
    if "FLOOD" in u or "TOO MANY" in u:
        m = re.search(r"(\d+)", s)
        w = m.group(1) if m else ""
        return f"⏳ تليجرام طالب انتظار{' ' + w + ' ثانية' if w else ''} — طلبت الكود هواي مرات على نفس الرقم."
    if "PHONE_NUMBER_BANNED" in u: return "🚫 هذا الرقم محظور من تليجرام."
    if "PHONE_NUMBER_INVALID" in u: return "❌ الرقم غلط — اكتبه بالصيغة الدولية ويبدأ بـ +"
    if "PHONE_NUMBER_UNOCCUPIED" in u: return "❌ ماكو حساب تليجرام بهذا الرقم."
    if "API_ID_PUBLISHED_FLOOD" in u: return "⚠️ الـ api_id مستعمل من ناس هواي — يحتاج api_id خاص."
    if "PHONE_CODE_INVALID" in u: return "❌ الكود غلط."
    if "PHONE_CODE_EXPIRED" in u: return "⌛ صلاحية الكود خلصت — اضغط «🔄 إرسال مرة ثانية»."
    if "PASSWORD_HASH_INVALID" in u: return "❌ باسورد التحقق بخطوتين غلط."
    if "AUTH_KEY" in u: return "⚠️ مشكلة بالجلسة — جرب من جديد."
    if "TIMEOUT" in u or "CONNECTION" in u: return "🌐 مشكلة نت — جرب مرة ثانية."
    return f"❌ {s[:120]}"

def code_menu():
    return InlineKeyboardMarkup([
        [KbBtn("🔄 إرسال الكود مرة ثانية", callback_data="resend_code", style="primary"),
         KbBtn("📞 اتصال هاتفي", callback_data="call_code", style="success")],
        [KbBtn("❌ إلغاء", callback_data="cancel_op", style="danger")],
    ])

def code_screen_text(phone, result):
    return (f"📨 **انبعث الكود** إلى `{phone}`\n\n{result.get('where','')}\n\n"
            "✍️ اكتب الكود هنا لما يوصل.\n"
            "⚠️ إذا الرقم مفتوح بتليجرام على تليفون: الكود ينزل بمحادثة «Telegram» داخل التطبيق، مو SMS.")

# ═══════════════════════════════════════════════════════════
# 🔗 روابط القنوات الموجودة داخل أزرار الرسائل (URL)
# ═══════════════════════════════════════════════════════════
_SKIP_TG_PATHS = {"share", "addstickers", "addemoji", "addtheme", "proxy", "socks", "iv",
                  "login", "setlanguage", "bg", "contact", "invoice", "giftcode",
                  "auth", "confirm", "s", "c", "blog", "apps", "premium", "boost"}

def chan_from_url(u):
    """يرجع @username أو رابط دعوة (+hash / joinchat/hash) من رابط زر، أو None"""
    if not u: return None
    m = re.search(r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/([^\s?#]+)", str(u).strip(), re.I)
    if not m: return None
    path = m.group(1).strip("/")
    if not path: return None
    low = path.lower()
    if low.startswith("joinchat/"):
        rest = path.split("/", 1)[1]
        return "joinchat/" + rest if rest else None
    if low.startswith("+"): return path
    segs = [s for s in path.split("/") if s]
    if not segs: return None
    if segs[0].lower() in _SKIP_TG_PATHS: return None
    if len(segs) > 1: return None
    nm = segs[0]
    if nm.lower().endswith("bot"): return None
    if not re.fullmatch(r"[A-Za-z0-9_]{4,32}", nm): return None
    return "@" + nm

def urls_in_markup(markup):
    out = []
    try:
        for row in markup.inline_keyboard:
            for b in row:
                c = chan_from_url(getattr(b, "url", None))
                if c and c not in out: out.append(c)
    except Exception:
        pass
    return out

# ═══ بداية الجزء 3 ═══

class AM:
    def __init__(self):
        self.clients = {}
        self._verified = {}     # uid -> آخر وقت تأكدنا فيه من الجلسة
        self._joined = {}       # uid -> set القنوات اللي انضم لها الحساب
        self.bot_app = None
        self.last_used = {}     # V9: uid -> آخر وقت استُخدم فيه الاتصال
        self._locks = {}        # V9: قفل لكل حساب

    def _uid_lock(self, uid):
        l = self._locks.get(uid)
        if l is None:
            l = asyncio.Lock()
            self._locks[uid] = l
        return l
    async def send_code(self, phone, force_call=False):
        c = None
        try:
            phone = phone.strip().replace(" ", "").replace("-", "")
            if not phone.startswith("+"): phone = "+" + phone
            c = Client(f"{SESSIONS}/p_{int(time.time()*1000)}", api_id=API_ID, api_hash=API_HASH, in_memory=False)
            await c.connect()
            if force_call:
                r = await c.invoke(raw.functions.auth.SendCode(
                    phone_number=phone, api_id=API_ID, api_hash=API_HASH,
                    settings=raw.types.CodeSettings(allow_flashcall=True, current_number=True,
                                                    allow_app_hash=True, allow_missed_call=True)))
                s = types.SentCode._parse(r)
            else:
                s = await c.send_code(phone)
            return {"ok": True, "client": c, "hash": s.phone_code_hash,
                    "kind": str(s.type), "where": code_where_text(s.type),
                    "timeout": s.timeout or 0}
        except FloodWait as e:
            try:
                if c: await c.disconnect()
            except Exception: pass
            return {"ok": False, "err": f"⏳ انتظر {e.value} ثانية — طلبت الكود هواي مرات على نفس الرقم."}
        except Exception as e:
            try:
                if c: await c.disconnect()
            except Exception: pass
            return {"ok": False, "err": telegram_error_ar(e)}

    async def resend_code(self, c, phone, h):
        try:
            s = await c.resend_code(phone, h)
            return {"ok": True, "hash": s.phone_code_hash, "where": code_where_text(s.type)}
        except FloodWait as e: return {"ok": False, "err": f"⏳ انتظر {e.value} ثانية."}
        except Exception as e: return {"ok": False, "err": telegram_error_ar(e)}

    async def sign_in(self, c, phone, h, code):
        try:
            u=await c.sign_in(phone, h, code); ses=await c.export_session_string()
            db.add_acc(phone, u.username, u.first_name, u.id, enc(ses)); self.clients[u.id]=c; self._verified[u.id]=time.time()
            return {"ok":True, "name":u.first_name}
        except SessionPasswordNeeded: return {"ok":False, "need_pass":True, "client":c}
        except Exception as e: return {"ok":False, "err": telegram_error_ar(e)}
    async def check_pass(self, c, pw):
        try:
            u=await c.check_password(pw); ses=await c.export_session_string()
            db.add_acc("", u.username, u.first_name, u.id, enc(ses), pw); self.clients[u.id]=c; self._verified[u.id]=time.time()
            return {"ok":True, "user_id": u.id}
        except Exception as e: return {"ok":False, "err":str(e)}
    def remove_account_session(self, uid):
        for pattern in [f"{SESSIONS}/l_{uid}*", f"{SESSIONS}/c_{uid}*", f"{SESSIONS}/p_{uid}*"]:
            for path in glob.glob(pattern):
                try:
                    if os.path.isdir(path): shutil.rmtree(path, ignore_errors=True)
                    else: os.remove(path)
                except: pass
    async def handle_deactivated(self, uid):
        self.clients.pop(uid, None)
        self._verified.pop(uid, None)
        self.last_used.pop(uid, None)
        db.del_acc_by_uid(uid)
        self.remove_account_session(uid)
    async def _evict_idle(self, keep=None):
        """V9: يقفل الاتصالات الساكنة فقط (أقدم من V9_IDLE_TTL) — أقل إعادة اتصال = فلود أقل"""
        try:
            if keep is None:
                keep = MAX_LIVE_CLIENTS - 1
            now = time.time()
            hard = keep + 12
            items = sorted(self.clients.items(), key=lambda kv: self.last_used.get(kv[0], 0))
            for uid, _c in items:
                if len(self.clients) <= keep:
                    break
                idle = now - self.last_used.get(uid, 0)
                if idle < V9_IDLE_TTL and len(self.clients) <= hard:
                    continue
                self.clients.pop(uid, None)
                self.last_used.pop(uid, None)
                try: await asyncio.wait_for(_c.stop(), timeout=3)
                except Exception: pass
        except Exception:
            pass
    async def close_all_clients(self):
        """يقفل كل الاتصالات — الذاكرة ترجع فاضية"""
        try:
            for _uid, _c in list(self.clients.items()):
                try: await asyncio.wait_for(_c.stop(), timeout=3)
                except Exception: pass
            self.clients.clear(); self.last_used.clear()
        except Exception:
            pass
    async def _v9_open(self, uid, sess):
        """V9: فتح اتصال منظّم — سيمفور عام + فاصل عشوائي + انتظار الفلود + 3 محاولات"""
        last = None
        for attempt in range(V9_CONNECT_RETRIES):
            c = None
            wait_after = 0.0
            try:
                async with _v9_sem():
                    await asyncio.sleep(random.uniform(*V9_CONNECT_GAP))
                    c = Client(f"{SESSIONS}/c_{uid}", api_id=API_ID, api_hash=API_HASH,
                               session_string=sess, no_updates=True,
                               sleep_threshold=V9_SLEEP_THRESHOLD)
                    await asyncio.wait_for(c.start(), timeout=45)
                V9_CONN_STAT["ok"] += 1
                return c
            except FloodWait as e:
                V9_CONN_STAT["flood"] += 1
                w = min(max(int(getattr(e, "value", 5) or 5), 1), 90)
                print(f"⏳ V9 flood uid={uid} wait={w}s", flush=True)
                wait_after = w + random.uniform(0.5, 2.0)
                last = e
            except UserDeactivated:
                try:
                    if c: await c.stop()
                except Exception: pass
                raise
            except Exception as e:
                last = e
                nm = type(e).__name__
                if nm in V9_DEAD_ERRS:
                    try:
                        if c: await c.stop()
                    except Exception: pass
                    raise
                V9_CONN_STAT["retry"] += 1
                wait_after = 1.0 * (attempt + 1) + random.uniform(0, 0.8)
            if wait_after:
                try:
                    if c: await c.stop()
                except Exception: pass
                if attempt < V9_CONNECT_RETRIES - 1:
                    await asyncio.sleep(wait_after)
        if last:
            raise last
        return None
    async def get_client(self, uid):
        async with self._uid_lock(uid):
            return await self._get_client_locked(uid)
    async def _get_client_locked(self, uid):
        if time.time() < V9_DEAD_UNTIL.get(uid, 0):
            return None
        if uid in self.clients:
            c = self.clients[uid]
            try:
                if getattr(c, "is_connected", False):
                    self.last_used[uid] = time.time()
                    self._verified[uid] = time.time()
                    return c
            except Exception:
                pass
            try:
                await c.get_me()
                self.last_used[uid] = time.time()
                self._verified[uid] = time.time()
                return c
            except UserDeactivated:
                await self.handle_deactivated(uid); return None
            except Exception:
                self.clients.pop(uid, None); self.last_used.pop(uid, None)
                V9_CONN_STAT["drop"] += 1
        a = db.get_by_uid(uid)
        if a and a['session_string']:
            try:
                await self._evict_idle(MAX_LIVE_CLIENTS - 1)
                c = await self._v9_open(uid, dec(a['session_string']))
                if c:
                    self.clients[uid] = c
                    self.last_used[uid] = time.time()
                    self._verified[uid] = time.time()
                    return c
            except UserDeactivated:
                await self.handle_deactivated(uid); return None
            except Exception as e:
                nm = type(e).__name__
                if nm in ("AuthKeyUnregistered", "AuthKeyInvalid", "AuthKeyDuplicated",
                          "SessionRevoked", "SessionExpired"):
                    V9_DEAD_UNTIL[uid] = time.time() + V9_DEAD_TTL
                    V9_CONN_STAT["dead"] += 1
                    print(f"⛔ V9 جلسة ميتة uid={uid} {nm}", flush=True)
                V9_CONN_STAT["fail"] += 1
        return None
    async def load_all(self):
        """V9: بلا اتصالات عند الإقلاع — الاتصال يصير عند الاستخدام فقط
        (كان يفتح 200+ اتصال مرة وحدة → 429 transport flood والبوت يتعطل)"""
        try:
            accs = db.all_acc()
            n = sum(1 for a in accs if a.get("session_string"))
            print(f"📊 جلسات جاهزة: {n}/{len(accs)} (تُفتح عند الاستخدام)", flush=True)
            return n
        except Exception as e:
            print(f"⚠️ load_all: {e}", flush=True)
            return 0
    async def import_session_file(self, filepath):
        try:
            temp_client = Client(filepath, api_id=API_ID, api_hash=API_HASH, in_memory=False, no_updates=True)
            await temp_client.start()
            me = await temp_client.get_me()
            existing = db.get_by_uid(me.id)
            if existing:
                await temp_client.stop(); return False, "موجود مسبقاً", None
            session_string = await temp_client.export_session_string()
            db.add_acc(getattr(me, 'phone_number', '') or '', getattr(me, 'username', '') or '',
                       getattr(me, 'first_name', '') or os.path.splitext(os.path.basename(filepath))[0],
                       me.id, enc(session_string), "")
            self.clients[me.id] = temp_client
            self._verified[me.id] = time.time()
            return True, f"✅ {me.first_name}", me.id
        except UserDeactivated:
            try: await temp_client.stop()
            except: pass
            return False, "الحساب محذوف أو معطل", None
        except Exception as e:
            return False, str(e), None
    # ── استيراد جلسات من ملفات ──
    async def _open_sess_client(self, base, api_id, api_hash, pw=""):
        """يفتح الجلسة، ولو الحساب عليه تحقق بخطوتين يطبّق الباسورد على طول"""
        c = None
        try:
            c = Client(base, api_id=api_id, api_hash=api_hash, no_updates=True)
            await asyncio.wait_for(c.start(), timeout=45)
            return c, None
        except SessionPasswordNeeded:
            if pw:
                try:
                    await asyncio.wait_for(c.check_password(pw), timeout=30)
                    return c, None
                except Exception as e:
                    try: await c.stop()
                    except: pass
                    return None, e
            try: await c.stop()
            except: pass
            return None, "pw_needed"
        except Exception as e:
            try:
                if c: await c.stop()
            except: pass
            return None, e

    async def _import_one_session(self, path, meta=None):
        meta = meta if isinstance(meta, dict) else {"pw": str(meta or "")}
        info = session_file_info(path)
        if not info:
            return ("fail", os.path.basename(path), None, "ملف مش جلسة صالحة")
        pw = str(meta.get("pw") or "")
        base = os.path.join(TEMP, f"cv_{int(time.time())}_{random.randint(10000, 99999)}")
        c = None
        keep = False
        try:
            if info["kind"] == "telethon":
                build_pyrogram_session(base + ".session", info["dc_id"], info["auth_key"], API_ID)
            else:
                shutil.copyfile(path, base + ".session")
                try:
                    _c = sqlite3.connect(base + ".session")
                    _c.execute("UPDATE sessions SET api_id=?", (API_ID,))
                    _c.commit(); _c.close()
                except: pass
            # جرّب api البوت الأول، ولو الجلسة متعملة بـ app تاني جرّب بتاعها
            tries = [(API_ID, API_HASH)]
            try:
                _aid = int(meta.get("api_id") or 0)
            except Exception:
                _aid = 0
            _ah = str(meta.get("api_hash") or "")
            if _aid and _ah and (_aid, _ah) != (API_ID, API_HASH):
                tries.append((_aid, _ah))
            err = None
            for tid, thash in tries:
                c, err = await self._open_sess_client(base, tid, thash, pw)
                if c:
                    break
                if not isinstance(err, Exception):
                    break
                if type(err).__name__ not in ("AuthKeyUnregistered", "AuthKeyInvalid",
                                              "AuthKeyDuplicated", "ApiIdInvalid", "ApiIdPublishedFlood"):
                    break
            if not c:
                if err == "pw_needed":
                    return ("fail", os.path.basename(path), None,
                            "الحساب عليه تحقق بخطوتين — ابعت مع الجلسة ملف JSON فيه الباسورد (twoFA)")
                if err is None:
                    err = RuntimeError("start_failed")
                if isinstance(err, Exception):
                    raise err
                raise RuntimeError(str(err))
            me = await asyncio.wait_for(c.get_me(), timeout=45)
            if not me: raise RuntimeError("no_me")
            uid_acc = me.id
            if db.get_by_uid(uid_acc):
                try: await c.stop()
                except: pass
                return ("dup", me.first_name or str(uid_acc), uid_acc, "موجود مسبقاً")
            await c.storage.user_id(uid_acc)
            await c.storage.is_bot(bool(getattr(me, "is_bot", False)))
            ss = await c.export_session_string()
            db.add_acc(getattr(me, "phone_number", "") or "", getattr(me, "username", "") or "",
                       getattr(me, "first_name", "") or "حساب", uid_acc, enc(ss), pw)
            # بنسيب الحساب شغال بدل ما نقفله ونعيد الاتصال (أسرع بكتير في الرشق)
            self.clients[uid_acc] = c
            self._verified[uid_acc] = time.time()
            keep = True
            return ("ok", getattr(me, "first_name", "") or str(uid_acc), uid_acc, "")
        except Exception as e:
            try:
                if c: await c.stop()
            except: pass
            nm = type(e).__name__
            friendly = {
                "UserDeactivated": "حساب محذوف",
                "AuthKeyUnregistered": "جلسة منتهية أو معمولة بـ app تاني",
                "SessionRevoked": "جلسة ملغاة",
                "SessionExpired": "جلسة منتهية",
                "AuthKeyDuplicated": "الجلسة شغالة في مكان تاني",
                "PhoneNumberBanned": "رقم محظور",
                "TimeoutError": "انتهى الوقت",
                "ConnectionError": "مفيش اتصال بتليجرام",
                "RuntimeError": "مفيش رد من تليجرام",
                "SessionPasswordNeeded": "محتاج باسورد التحقق بخطوتين — ابعته في ملف JSON مع الجلسة",
                "PasswordHashInvalid": "باسورد التحقق بخطوتين غلط",
                "AuthKeyInvalid": "الجلسة بايظة أو مش من نفس الـ API",
                "FileNotFoundError": "ملف الجلسة اتشال قبل ما يتقري — ابعته تاني",
                "OSError": "مشكلة في قراءة/كتابة ملف الجلسة",
                "ValueError": "ملف الجلسة مش صالح",
            }.get(nm, nm)
            return ("fail", os.path.basename(path), None, friendly)
        finally:
            if not keep:
                for f in glob.glob(base + "*"):
                    try: os.remove(f)
                    except: pass

    async def _save_doc(self, message, folder, safe):
        """ينزّل الملف: مسار مباشر الأول، ولو فشل ينزّله في الذاكرة ويكتبه بنفسه."""
        dest = os.path.join(folder, safe)
        why = ""
        try:
            os.makedirs(folder, exist_ok=True)
            got = await message.download(file_name=dest)
            if got and os.path.exists(got) and os.path.getsize(got) > 0:
                return got, ""
            why = "ملف فاضي"
        except Exception as e:
            why = type(e).__name__
        try:
            buf = await message.download(in_memory=True)
            if buf:
                data = buf.getvalue() if hasattr(buf, "getvalue") else buf.read()
                if data:
                    os.makedirs(folder, exist_ok=True)
                    with open(dest, "wb") as fh:
                        fh.write(data)
                    if os.path.getsize(dest) > 0:
                        return dest, ""
        except Exception as e:
            why = (why + "/" if why else "") + type(e).__name__
        return None, why or "فاضي"

    async def import_session_files(self, message):
        stamp = int(time.time())
        try:
            os.makedirs(TEMP, exist_ok=True)
        except Exception:
            pass
        folder = tempfile.mkdtemp(prefix=f"sess_{stamp}_", dir=TEMP)
        res = {"ok": [], "dup": 0, "fail": [], "new": []}
        stage = "البدء"
        try:
            doc = message.document
            name = getattr(doc, "file_name", None) or f"file_{stamp}.session"
            safe = re.sub(r"[^\w\.\+\-]", "_", name)[-80:]
            if not safe or safe.startswith("."):
                safe = f"file_{stamp}.session"
            _fsz = int(getattr(doc, "file_size", 0) or 0)
            if _fsz > 20 * 1024 * 1024:
                res["fail"].append((name, f"حجمه {_fsz/1048576:.1f} ميجا — تلجرام بيمنع البوت ينزّل أكتر من 20 ميجا، قسّمه جزئين وابعتهم ورا بعض"))
                return res
            stage = "تحميل الملف"
            saved, why_dl = await self._save_doc(message, folder, safe)
            if not saved or not os.path.exists(saved):
                res["fail"].append((name, f"تعذر تحميل الملف من تلجرام ({why_dl or 'مش موجود'}) — ابعته تاني"))
                return res
            low_name = saved.lower()
            stage = "فك الملف"
            kind = detect_archive(saved)
            is_arch = kind in ("zip", "rar", "7z", "tar", "gzip", "bzip2", "xz")
            if is_arch or not low_name.endswith(".session"):
                if low_name.endswith((".json", ".txt", ".csv")) and not is_arch:
                    res["fail"].append((name, "ده ملف بيانات (JSON/TXT) مش أرشيف جلسات — ابعته مع ملف .session"))
                    return res
                ok_arc, why = extract_archive(saved, folder)
                if not ok_arc:
                    res["fail"].append((name, why))
                    return res
                # فك أي أرشيف جوّه أرشيف
                for _round in range(2):
                    inner = []
                    for rd, _, fsx in os.walk(folder):
                        for f in fsx:
                            if f.lower().endswith(ARCHIVE_EXTS):
                                fp = os.path.join(rd, f)
                                try:
                                    if os.path.getsize(fp) > 800:
                                        inner.append(fp)
                                except Exception:
                                    pass
                    if not inner:
                        break
                    for ip in inner:
                        try:
                            extract_archive(ip, os.path.dirname(ip))
                            os.remove(ip)
                        except Exception:
                            pass
            paths = []
            metas = []
            stage = "قراءة الجلسات"
            for root_dir, _, fs in os.walk(folder):
                for f in fs:
                    p = os.path.join(root_dir, f)
                    if f.lower().endswith(".session"):
                        paths.append(p)
                    elif f.lower().endswith((".json", ".txt")):
                        _mj = session_meta_from_json(p)
                        if _mj:
                            metas.append(_mj)
            lookup = {}
            for _mj in metas:
                for _k in _mj["keys"]:
                    lookup[_k] = _mj
                    _d = re.sub(r"\D", "", _k)
                    if _d:
                        lookup.setdefault(_d, _mj)

            def meta_for(fp):
                n = _norm_skey(fp)
                if n in lookup:
                    return lookup[n]
                d = re.sub(r"\D", "", n)
                if d and d in lookup:
                    return lookup[d]
                if len(metas) == 1:
                    return metas[0]
                return {}
            paths = sorted(set(paths))[:150]
            if not paths:
                if any(f.lower().endswith((".key_datas", "key_datas")) for _, _, fsx in os.walk(folder) for f in fsx)                         or any("tdata" in d.lower() for d, _, _ in os.walk(folder)):
                    res["fail"].append((name, "ده مجلد tdata بتاع تيليجرام ديسكتوب مش جلسات — اعمله تصدير .session"))
                else:
                    res["fail"].append((name, "الملف اتفك بس مفيش جوه ولا ملف .session"))
                return res
            stage = "تشغيل الجلسات"
            sem = asyncio.Semaphore(5)
            cap = _import_cap()
            async def one(p):
                async with sem:
                    async with cap:
                        return await self._import_one_session(p, meta_for(p))
            results = await asyncio.gather(*(one(p) for p in paths))
            for st, label, uid_acc, reason in results:
                if st == "ok":
                    res["ok"].append(label); res["new"].append(uid_acc)
                elif st == "dup":
                    res["dup"] += 1
                else:
                    res["fail"].append((label, reason))
            return res
        except Exception as e:
            res["fail"].append(("استيراد", f"خطأ في {stage}: {type(e).__name__} — ابعته تاني"))
            return res
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    async def join_ch(self, client, channel):
        try:
            ch = channel.strip() if channel.startswith("@") else "@"+channel.strip()
            uid = getattr(getattr(client, "me", None), "id", None) or id(client)
            done = self._joined.setdefault(uid, set())
            key = ch.lower()
            if key in done:
                return True
            await client.join_chat(ch)
            done.add(key)
            return True
        except UserAlreadyParticipant:
            try: self._joined.setdefault(getattr(getattr(client, "me", None), "id", None) or id(client), set()).add((channel.strip() if channel.startswith("@") else "@"+channel.strip()).lower())
            except Exception: pass
            return True
        except FloodWait as e: await asyncio.sleep(min(getattr(e, "value", 1), 3)); return await self.join_ch(client, channel)
        except: return False
    async def click_button_by_text(self, client, msg, bot_username, target_text):
        if not msg.reply_markup: return False
        for row in msg.reply_markup.inline_keyboard:
            for btn in row:
                if target_text in (btn.text or "") or (btn.text or "") == target_text:
                    try: await msg.click(btn.text); await asyncio.sleep(CLICK_PAUSE); return True
                    except:
                        try: await client.request_callback_answer(bot_username, msg.id, btn.callback_data); await asyncio.sleep(CLICK_PAUSE); return True
                        except: pass
        return False
    async def click_button_obj(self, client, msg, bot_username, btn):
        try:
            await client.request_callback_answer(bot_username, msg.id, btn.callback_data)
            await asyncio.sleep(CLICK_PAUSE); return True
        except:
            try:
                if btn.text:
                    await msg.click(btn.text); await asyncio.sleep(CLICK_PAUSE); return True
            except: pass
        return False
    async def v13_verify_click(self, client, bot_username):
        """V13: بعد الانضمام للقناة — نضغط زر التحقق فقط (إن وجد) بدل إعادة إرسال /start"""
        try:
            got = await _recent_msgs(client, bot_username, 6)
            msgs = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
            for mm in msgs:
                mk = getattr(mm, "reply_markup", None)
                if not mm or not mk: continue
                for row in (getattr(mk, "inline_keyboard", None) or []):
                    for b in row:
                        bt = (getattr(b, "text", "") or "").strip()
                        cb = getattr(b, "callback_data", None)
                        if not cb or not bt: continue
                        if any(k in bt for k in ("تحقق", "تأكيد", "تم الاشتراك", "لقد اشتركت", "تحقق من الاشتراك")):
                            try:
                                await client.request_callback_answer(bot_username, mm.id, cb, timeout=6)
                            except Exception:
                                pass
                            await asyncio.sleep(_sp(0.6))
                            return True
        except Exception:
            pass
        return False
    async def solve_captcha_buttons(self, client, bot_username, name=""):
        try:
            await asyncio.sleep(0.12)
            msgs = []
            got = await _recent_msgs(client, bot_username, 8)
            for msg in (got if isinstance(got, (list, tuple)) else ([got] if got else [])):
                if msg and (msg.text or msg.caption): msgs.append(msg)
            for msg in msgs:
                if await self._try_solve_msg(client, bot_username, msg, name):
                    return True, f"✅ {name} - تم تجاوز التحقق"
            return True, f"✅ {name} - بدون كابتشا"
        except Exception as e: return False, f"❌ {name} - {str(e)}"

    async def _try_solve_msg(self, client, bot_username, msg, name=""):
        """يحاول يحل أي نوع تحقق برسالة واحدة. يرجع True إذا ضغط زر"""
        text = (msg.text or msg.caption or "").strip()
        markup = getattr(msg, "reply_markup", None)
        if not text or not markup: return False
        try:
            buttons = [b for row in markup.inline_keyboard for b in row]
        except Exception:
            return False
        cb_btns = [b for b in buttons if getattr(b, "callback_data", None)]
        if not cb_btns: return False
        low = text.lower()

        # 1) زر تحقق جاهز ("لست روبوت" / تأكيد / متابعة / verify)
        ready_kw = ["لست روبوت", "لست روبوتاً", "ما انا روبوت", "تأكيد", "تحقق", "التحقق",
                    "متابعة", "اضغط للتحقق", "verify", "confirm", "continue", "i'm not a robot",
                    "start", "ابدأ", "اضغط هنا"]
        for b in cb_btns:
            bt = (b.text or "").strip()
            btl = bt.lower()
            for kw in ready_kw:
                if kw in bt or kw in btl:
                    if await self.click_button_obj(client, msg, bot_username, b): return True

        # 2) رياضيات
        result = solve_math_captcha(text)
        if result is not None:
            for b in cb_btns:
                if str(result) in (b.text or ""):
                    if await self.click_button_obj(client, msg, bot_username, b): return True

        # 3) إيموجي مطلوب — يدعم الإيموجي المميز (premium / custom emoji)
        tgt = cap_target(msg)
        target = tgt.get("alt") or extract_target_emoji(text) or extract_emoji_from_captcha(text)
        if tgt.get("doc") or target:
            matches = []
            if target:
                want = normalize_emoji(target)
                for b in cb_btns:
                    bt = normalize_emoji(b.text or "")
                    if want and (want == bt or want in bt):
                        matches.append(b)
                    elif want and any(normalize_emoji(e) == want for e in extract_all_emojis(b.text or "")):
                        matches.append(b)
            if len(matches) == 1:
                if await self.click_button_obj(client, msg, bot_username, matches[0]): return True
            else:
                ok, _lbl = await self._premium_solve(client, bot_username, msg, name)
                if ok: return True

        # 4) كلمة بين علامات تنصيص أو «» أو "" موجودة بالرسالة وبنفس الوقت زر
        for m in re.findall(r"[«\"\']([^\"»\']{2,20})[»\"\']", text):
            w = m.strip()
            for b in cb_btns:
                if w and w == (b.text or "").strip():
                    if await self.click_button_obj(client, msg, bot_username, b): return True

        # 4.5) نص زر مكتوب حرفياً داخل الرسالة (واحد بس)
        _txt_hits = []
        for b in cb_btns:
            bt = (b.text or "").strip()
            if len(bt) >= 2 and bt and bt in text:
                _txt_hits.append(b)
        if len(_txt_hits) == 1:
            if await self.click_button_obj(client, msg, bot_username, _txt_hits[0]): return True

        # 5) رقم كابتشا
        code = solve_captcha_numbers(text)
        if code:
            for b in cb_btns:
                if code in (b.text or ""):
                    if await self.click_button_obj(client, msg, bot_username, b): return True

        # 6) آخر حل: زر واحد بس + الرسالة تقول اضغط
        if len(cb_btns) == 1 and any(k in low for k in ["اضغط", "تحقق", "كابتشا", "captcha", "verify"]):
            if await self.click_button_obj(client, msg, bot_username, cb_btns[0]): return True
        return False

    async def auto_join_from_bot(self, client, bot_username, name=""):
        """يشوف أزرار آخر رسائل البوت: إذا بيها رابط قناة → ينضم تلقائي، ويرجع عدد القنوات"""
        joined = 0
        try:
            got = await _recent_msgs(client, bot_username, 4)
            msgs = [m for m in (got if isinstance(got, (list, tuple)) else ([got] if got else []))
                    if m and getattr(m, "reply_markup", None)]
            for msg in msgs:
                for target in urls_in_markup(msg.reply_markup):
                    try:
                        await client.join_chat(target)
                        joined += 1
                    except UserAlreadyParticipant:
                        joined += 1
                    except FloodWait as e:
                        await asyncio.sleep(min(getattr(e, "value", 1), 3))
                    except Exception:
                        pass
        except Exception:
            pass
        return joined
    async def do_ref_with_captcha(self, client, bot_link, channels, name=""):
        try:
            if channels:
                for ch in channels: await self.join_ch(client, ch)
            link = bot_link.replace("https://t.me/","").replace("http://t.me/","")
            if "?" in link:
                bot_username, param = link.split("?",1); bot_username = bot_username.strip(); start_param = param.replace("start=","").strip()
            else: bot_username = link.strip(); start_param = ""
            start_text = f"/start {start_param}" if start_param else "/start"
            t0 = time.time()
            await client.send_message(bot_username, start_text)
            await wait_bot_msg(client, bot_username, after_ts=t0, timeout=2.0)
            joined = await self.auto_join_from_bot(client, bot_username, name)
            if joined:
                await asyncio.sleep(0.05)
                try: await client.send_message(bot_username, start_text)
                except Exception: pass
                await wait_bot_msg(client, bot_username, after_ts=time.time(), timeout=1.5)
            return await self.solve_captcha_buttons(client, bot_username, name)
        except Exception as e: return False, f"❌ {name} - {str(e)}"
    async def mass_ref_with_captcha(self, uid, accs, link, channels, msg=None):
        async def func(c, name): return await self.do_ref_with_captcha(c, link, channels, name)
        return await self.mass_execute(uid, accs, func, msg, "🚀🔐", 100)
    async def vote_with_captcha_buttons(self, client, channel, vote_link, name=""):
        try:
            await self.join_ch(client, channel)
            link = vote_link.replace("https://t.me/","").replace("http://t.me/","")
            if "?" not in link: return False, f"❌ {name} - رابط غير صالح"
            bot_username, param = link.split("?", 1)
            bot_username = bot_username.strip(); start_param = param.replace("start=", "").strip()
            send_time = time.time()
            await client.send_message(bot_username, f"/start {start_param}")
            # ⚡ انتظار ذكي: أول ما يرد البوت نكمل
            target_msg = await wait_bot_msg(client, bot_username, after_ts=send_time, timeout=2.2)
            if target_msg is not None:
                txt0 = _plain(target_msg.text or target_msg.caption)
                if any(k in txt0 for k in ("اشترك", "انضم", "قناة", "قناه", "الاشتراك", "للاشتراك", "شترك")):
                    if await self.auto_join_from_bot(client, bot_username, name):
                        t1 = time.time()
                        try: await client.send_message(bot_username, f"/start {start_param}")
                        except Exception: pass
                        nm = await wait_bot_msg(client, bot_username, after_ts=t1, timeout=1.8)
                        if nm is not None: target_msg = nm
            if target_msg is None:
                target_msg = await wait_bot_msg(client, bot_username, after_ts=send_time, timeout=1.0)
            if not target_msg: return True, f"✅ {name} - بدون كابتشا"
            text = target_msg.text or target_msg.caption or ""
            buttons = target_msg.reply_markup.inline_keyboard
            result = solve_math_captcha(text)
            if result is not None:
                if await self.click_button_by_text(client, target_msg, bot_username, str(result)):
                    await asyncio.sleep(CLICK_PAUSE); return True, f"✅ {name} - رياضيات: {result}"
            tgt = cap_target(target_msg)
            target = tgt.get("alt") or extract_target_emoji(text)
            if tgt.get("doc") or target:
                ok_e, lbl_e = await self._premium_solve(client, bot_username, target_msg, name)
                if ok_e:
                    await asyncio.sleep(CLICK_PAUSE); return True, lbl_e
            if await self._try_solve_msg(client, bot_username, target_msg, name):
                await asyncio.sleep(CLICK_PAUSE); return True, f"✅ {name} - تحقق"
            if is_emoji_captcha_text(text) and buttons:
                return await self._premium_emoji_trial(client, target_msg, bot_username, name)
            code = solve_captcha_numbers(text)
            if code:
                if await self.click_button_by_text(client, target_msg, bot_username, code):
                    await asyncio.sleep(CLICK_PAUSE); return True, f"✅ {name} - رقم: {code}"
            # 6) نوع كابتشا أقوى/غير معروف → نسأل المالك (بدون تخمين)
            if buttons and getattr(self, "bot_app", None):
                flat = [b for row in buttons for b in row if getattr(b, "callback_data", None)]
                if flat:
                    idx = await self._ask_owner_pick(client, bot_username, target_msg, flat,
                                                     f"any|{bot_username}|{cap_sig(flat)}", name)
                    if idx is not None and 0 <= idx < len(flat):
                        if await self.click_button_obj(client, target_msg, bot_username, flat[idx]):
                            await asyncio.sleep(0.15)
                            return True, f"✅ {name} - يدوي"
            return True, f"✅ {name} - بدون كابتشا"
        except Exception as e:
            return False, f"❌ {name} - {str(e)}"
    # ───────── محرك كابتشا الإيموجي المميز (premium emoji) ─────────
    async def _cap_after_click(self, client, bot_username, msg):
        """نتيجة الضغط: ok / retry / unknown (+ الرسالة الجديدة) — باستقصاء سريع بدل نوم ثابت"""
        ok_words = ("✅", "تم التحقق", "تم الاشتراك", "تم الانضمام", "بنجاح", "أهلاً", "اهلا وسهلا", "مرحبا", "نجاح", "تم بنجاح", "شكراً", "شكرا")
        bad_words = ("❌", "خطأ", "خطا", "غلط", "حاول مرة", "حاول مره", "انتهت المحاولات", "إجابة خاطئة", "اجابة خاطئة", "خطأ!")
        old_txt = _plain(msg.text or msg.caption)
        click_ts = time.time()
        deadline = click_ts + 1.6
        step = 0
        while True:
            await asyncio.sleep(0.1 if step < 4 else 0.2)
            step += 1
            fresh = None
            try:
                fresh = await client.get_messages(bot_username, msg.id)
            except Exception:
                fresh = None
            if fresh is not None:
                new_txt = _plain(getattr(fresh, "text", "") or getattr(fresh, "caption", ""))
                if new_txt and new_txt != old_txt:
                    if any(w in new_txt for w in bad_words):
                        return "retry", fresh
                    if any(w in new_txt for w in ok_words):
                        return "ok", fresh
                    if is_emoji_captcha_text(new_txt) and getattr(fresh, "reply_markup", None):
                        return "retry", fresh
                    return "ok", fresh
            # لو الرسالة اتعدلت/اتمسحت — نشوف آخر الرسايل
            if fresh is None or step % 2 == 0:
                try:
                    got = await _recent_msgs(client, bot_username, 3)
                    latest = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
                except Exception:
                    latest = []
                for nm in latest:
                    if not nm or nm.id == msg.id:
                        continue
                    try:
                        if nm.date and nm.date.timestamp() < click_ts - 1.5:
                            continue
                    except Exception:
                        pass
                    t = _plain(nm.text or nm.caption)
                    if any(w in t for w in bad_words):
                        return "retry", nm
                    if getattr(nm, "reply_markup", None) and is_emoji_captcha_text(t):
                        return "retry", nm
                    if any(w in t for w in ok_words) and not is_emoji_captcha_text(t):
                        return "ok", nm
            if time.time() >= deadline:
                return "unknown", None

    async def _ask_owner_pick(self, client, bot_username, msg, btns, key, name=""):
        """يسأل المالك عن الزر الصحيح — وكل الحسابات اللي عليها نفس الكابتشا تستفيد من نفس الجواب"""
        try:
            fut = _OWNER_CAP_FUT.get(key)
            if fut is not None:
                try:
                    return await asyncio.wait_for(asyncio.shield(fut), timeout=CAPTCHA_WAIT)
                except Exception:
                    return None
            loop = asyncio.get_event_loop()
            fut = loop.create_future()
            _OWNER_CAP_FUT[key] = fut
            try:
                bdata = []
                for b in btns:
                    cb = getattr(b, "callback_data", None)
                    cbs = cb.hex() if isinstance(cb, (bytes, bytearray)) else _plain(cb)
                    bdata.append((b.text or "?", cbs))
                ans = await send_captcha_to_owner(
                    self.bot_app, bdata, caption=name, bot_username=bot_username,
                    user_client=client, target_msg=msg
                )
                chosen = ""
                if ans:
                    chosen = ans[len("capans_"):] if ans.startswith("capans_") else str(ans)
                idx = None
                try:
                    _i = int(chosen)
                    if 0 <= _i < len(bdata):
                        idx = _i
                except Exception:
                    for i, (_t, cbs) in enumerate(bdata):
                        if cbs == chosen:
                            idx = i
                            break
                if not fut.done():
                    fut.set_result(idx)
                return idx
            finally:
                _OWNER_CAP_FUT.pop(key, None)
        except Exception:
            return None

    async def _ask_owner_captcha(self, client, bot_username, msg, btns, sig, doc, name=""):
        return await self._ask_owner_pick(client, bot_username, msg, btns,
                                          f"{bot_username}|{sig}|{doc}", name)

    async def _premium_solve(self, client, bot_username, msg, name="", _depth=0):
        """حل كابتشا الإيموجي المميز بذكاء:
        1) معرّف الإيموجي المميز (doc id)  2) الحرف المطابق  3) تشابه الاسم (يونيكود)
        4) الكاش المتعلَّم  5) سؤال المالك — بدون تخمين عشوائي بين الأزرار"""
        try:
            markup = getattr(msg, "reply_markup", None)
            if not markup:
                return False, f"❌ {name} - بدون أزرار"
            btns = [b for row in markup.inline_keyboard for b in row if getattr(b, "callback_data", None)]
            if not btns:
                return False, f"❌ {name} - بدون أزرار"
            infos = [cap_button_info(b) for b in btns]
            sig = cap_sig(btns)
            tgt = cap_target(msg)
            doc = tgt.get("doc")
            alt = tgt.get("alt")
            if _depth == 0:
                cap_log(f"{bot_username} | doc={doc} alt={alt!r} n={len(btns)} "
                        f"texts={[i[1] for i in infos]} data={[i[2][:40] for i in infos]}")
            tried = cap_neg_get(bot_username, sig, doc)
            idx, how = cap_pick(infos, tgt)
            if idx is None and doc:
                ci = cap_cache_get(bot_username, sig, doc)
                if ci is not None and 0 <= ci < len(btns) and ci not in tried:
                    idx, how = ci, "cache"
            # لو المطابقة الحرفية فشلت: نجرب المرشحين المرتبين حسب التشابه (بحد أقصى مرشح)
            chain = []
            if idx is not None:
                chain.append((idx, how))
            for ci_, cw in _rank_buttons(infos, alt, doc):
                if ci_ != idx:
                    chain.append((ci_, cw))
            for cand, why in chain[:2]:
                if cand is None or not (0 <= cand < len(btns)) or cand in tried:
                    continue
                if not await self.click_button_obj(client, msg, bot_username, btns[cand]):
                    continue
                st, nm = await self._cap_after_click(client, bot_username, msg)
                if st == "ok":
                    cap_cache_set(bot_username, sig, doc, cand)
                    cap_log(f"{bot_username} LEARN doc={doc} -> idx={cand} ({why})")
                    return True, f"✅ {name} - إيموجي ({why})"
                if st == "unknown":
                    cap_cache_set(bot_username, sig, doc, cand)
                    return True, f"✅ {name} - إيموجي"
                # غلط — نسجّل ونوقف التخمين
                cap_neg_add(bot_username, sig, doc, cand)
                cap_log(f"{bot_username} WRONG {why} idx={cand} doc={doc}")
                if nm is not None and getattr(nm, "reply_markup", None) and is_emoji_captcha_text(_plain(nm.text or nm.caption)):
                    return await self._premium_solve(client, bot_username, nm, name, _depth + 1)
                break
            # ما قدرنا نحدد الزر بثقة → نسأل المالك (وما نخمّن عشوائي)
            if _depth == 0 and getattr(self, "bot_app", None):
                oi = await self._ask_owner_captcha(client, bot_username, msg, btns, sig, doc, name)
                if oi is not None and 0 <= oi < len(btns):
                    cap_cache_set(bot_username, sig, doc, oi)
                    if await self.click_button_obj(client, msg, bot_username, btns[oi]):
                        st, _nm = await self._cap_after_click(client, bot_username, msg)
                        if st != "retry":
                            return True, f"✅ {name} - إيموجي (يدوي)"
            return False, f"❌ {name} - إيموجي ما تعرّفت عليه (doc {doc})"
        except Exception as e:
            return False, f"❌ {name} - {str(e)}"

    async def _premium_emoji_trial(self, client, target_msg, bot_username, name=""):
        ok, label = await self._premium_solve(client, bot_username, target_msg, name)
        if ok:
            return True, label or f"✅ {name} - إيموجي"
        return False, label or f"❌ {name} - فشل الإيموجي"
    async def mass_vote_captcha_turbo(self, uid, accs, channel, vote_link, required_votes, msg=None, mode="seconds", seconds=5):
        successful = 0; failed = 0
        cancel_flags[uid] = False; start = time.time()
        if mode == "turbo":
            async def process_vote(acc):
                client = await self.get_client(acc['user_id'])
                if not client: return False
                name = acc['first_name'] or str(acc['user_id'])
                success, _ = await self.vote_with_captcha_buttons(client, channel, vote_link, name)
                return success
            idx = 0
            while idx < len(accs) and successful < required_votes:
                if cancel_flags.get(uid, False): break
                batch = accs[idx:idx+16]
                batch_start = time.time()
                results = await asyncio.gather(*[process_vote(a) for a in batch])
                for success in results:
                    if success:
                        successful += 1
                        if successful >= required_votes: break
                    else: failed += 1
                idx += 16
                if msg:
                    try: await msg.edit_text(f"⚡🗳 {successful}/{required_votes}\n❌ {failed}\n✅ {min(idx, len(accs))}/{len(accs)}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < len(accs):
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            async def process_vote_sec(acc):
                client = await self.get_client(acc['user_id'])
                if not client: return False
                name = acc['first_name'] or str(acc['user_id'])
                success, _ = await self.vote_with_captcha_buttons(client, channel, vote_link, name)
                return success
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False): break
                if successful >= required_votes: break
                s = await process_vote_sec(acc)
                if s: successful += 1
                else: failed += 1
                if msg:
                    try: await msg.edit_text(f"🕐🗳 {successful}/{required_votes}\n❌ {failed}", reply_markup=cancel_button())
                    except: pass
                if i < len(accs) - 1:
                    for _ in range(seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return successful, failed, time.time()-start, cancel_flags.get(uid, False)
    async def mass_roulette_scheduled(self, uid, accs, roulette_link, mode="seconds", interval_seconds=6, msg=None):
        successful = 0; failed = 0
        cancel_flags[uid] = False
        start = time.time()
        total = len(accs)
        if mode == "turbo":
            idx = 0
            while idx < total:
                if cancel_flags.get(uid, False): break
                batch = accs[idx:idx+16]
                batch_start = time.time()
                async def process_one(acc):
                    client = await self.get_client(acc['user_id'])
                    if not client: return False, "جلسة غير شغالة"
                    name = acc['first_name'] or str(acc['user_id'])
                    try:
                        s, _ = await self.do_roulette(client, roulette_link, name)
                        return s, name
                    except Exception as e:
                        return False, f"{name}: {type(e).__name__}"
                results = await asyncio.gather(*[process_one(a) for a in batch])
                for success, info in results:
                    if success:
                        successful += 1
                        await send_log(f"✅ [{info}] روليت ناجح", silent=True)
                    else:
                        failed += 1
                        await send_log(f"❌ [{info}] فشل", silent=True)
                idx += 16
                if msg:
                    try: await msg.edit_text(f"⚡🎰 {idx}/{total}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < total:
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False): break
                client = await self.get_client(acc['user_id'])
                if not client:
                    failed += 1
                    await send_log(f"❌ [{acc.get('first_name') or acc['user_id']}] جلسة غير شغالة", silent=True)
                else:
                    name = acc['first_name'] or str(acc['user_id'])
                    try:
                        success, _ = await self.do_roulette(client, roulette_link, name)
                        if success:
                            successful += 1
                            await send_log(f"✅ [{name}] روليت ناجح", silent=True)
                        else:
                            failed += 1
                            await send_log(f"❌ [{name}] فشل", silent=True)
                    except Exception as e:
                        failed += 1
                        await send_log(f"❌ [{name}] استثناء: `{type(e).__name__}`", silent=True)
                if msg:
                    try: await msg.edit_text(f"🕐🎰 {i+1}/{total}\n✅ {successful} | ❌ {failed}\n⏱ كل {interval_seconds}ث", reply_markup=cancel_button())
                    except: pass
                if i < total - 1:
                    for _ in range(interval_seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return successful, failed, time.time() - start, cancel_flags.get(uid, False)
    async def do_roulette(self, client, roulette_link, name=""):
        try:
            link = roulette_link.replace("https://t.me/", "").replace("http://t.me/", "").strip()
            parts = link.split("/")
            if parts[0] == "c" and len(parts) >= 3:
                chat_id = int("-100" + parts[1]); msg_id = int(parts[2])
            elif len(parts) >= 2:
                chat_id = parts[0]; msg_id = int(parts[1])
            else: return False, f"❌ {name} - رابط غير صالح"
            if not str(chat_id).startswith("-100"):
                try: await client.join_chat(f"@{chat_id}")
                except UserAlreadyParticipant: pass
                except Exception: pass
            await asyncio.sleep(0.08)
            msg = None
            for attempt in range(3):
                try:
                    msg = await client.get_messages(chat_id, msg_id)
                    if msg: break
                except: await asyncio.sleep(0.4)
            if not msg: return False, f"❌ {name} - لا يمكن قراءة الرسالة"
            here_url = None
            for ent in (msg.entities or msg.caption_entities or []):
                url = getattr(ent, 'url', None)
                if url and "t.me/" in url: here_url = url; break
            if not here_url and msg.reply_markup:
                for row in msg.reply_markup.inline_keyboard:
                    for btn in row:
                        if btn.url and "t.me/" in btn.url: here_url = btn.url; break
                    if here_url: break
            if not here_url:
                text = msg.text or msg.caption or ""
                url_match = re.search(r'https?://t\.me/[^\s]+', text)
                if url_match: here_url = url_match.group(0)
            if here_url: await self._follow_and_handle_conditions(client, here_url, name)
            await asyncio.sleep(0.4)
            try:
                msg_fresh = await client.get_messages(chat_id, msg_id)
                if msg_fresh and msg_fresh.reply_markup:
                    for row in msg_fresh.reply_markup.inline_keyboard:
                        for btn in row:
                            txt = (btn.text or "").strip()
                            if any(k in txt for k in ["المشاركة", "شارك", "سحب", "اشترك"]):
                                try:
                                    if btn.callback_data:
                                        await client.request_callback_answer(chat_id, msg_id, btn.callback_data)
                                    elif btn.url:
                                        await self._follow_and_handle_conditions(client, btn.url, name)
                                    await asyncio.sleep(0.1)
                                except: pass
                                break
            except: pass
            return True, f"✅ {name}"
        except Exception as e:
            return False, f"❌ {name} - {str(e)}"
    async def _follow_and_handle_conditions(self, client, url, name=""):
        try:
            clean = url.replace("https://t.me/", "").replace("http://t.me/", "").strip()
            if "?" in clean:
                bot_username, param = clean.split("?", 1)
                param = param.replace("start=", "").replace("startgroup=", "").strip()
                send_time = time.time()
                await client.send_message(bot_username.strip(), f"/start {param}")
                await wait_bot_msg(client, bot_username.strip(), after_ts=send_time, timeout=1.6)
                await self._process_bot_flow(client, bot_username.strip(), name, send_time, max_rounds=8)
                return
            elif clean.count("/") >= 1:
                parts = clean.split("/")
                if parts[0] == "c" and len(parts) >= 3:
                    inner_chat = int("-100" + parts[1]); inner_id = int(parts[2])
                else:
                    inner_chat = parts[0]; inner_id = int(parts[1])
                if not str(inner_chat).startswith("-100"):
                    try: await client.join_chat(f"@{inner_chat}"); await asyncio.sleep(0.05)
                    except: pass
                try:
                    inner_msg = await client.get_messages(inner_chat, inner_id)
                    if inner_msg and inner_msg.reply_markup:
                        for row in inner_msg.reply_markup.inline_keyboard:
                            for btn in row:
                                if btn.url and "t.me/" in btn.url:
                                    await self._follow_and_handle_conditions(client, btn.url, name); return
                                elif btn.callback_data:
                                    try:
                                        await client.request_callback_answer(inner_chat, inner_id, btn.callback_data)
                                        await asyncio.sleep(0.1)
                                    except: pass
                                    return
                except: pass
        except: pass
    async def _process_bot_flow(self, client, bot_username, name="", send_time=None, max_rounds=8):
        if send_time is None: send_time = time.time()
        for round_num in range(max_rounds):
            target_msg = None
            try:
                got = await _recent_msgs(client, bot_username, 4)
                for m in (got if isinstance(got, (list, tuple)) else ([got] if got else [])):
                    if not m: continue
                    if m.date and m.date.timestamp() < send_time - 10: continue
                    if getattr(m, "reply_markup", None): target_msg = m; break
            except: pass
            if not target_msg: break
            text = target_msg.text or target_msg.caption or ""
            buttons = target_msg.reply_markup.inline_keyboard
            is_join_request = any(k in text for k in ["انضم", "اشترك", "قناة", "قناه", "تفضل بالانضمام", "يجب الانضمام", "شترك بالقناه", "عليك الانضمام", "الاشتراك", "للاشتراك", "كون مشترك"])
            if is_join_request:
                channels = re.findall(r'@([A-Za-z0-9_]{4,})', text)
                links = re.findall(r't\.me/([A-Za-z0-9_]+)', text)
                all_channels = list(set(channels + links))
                skip = ["joinchat", "addstickers", "share", "c", "s", "iv", "proxy"]
                all_channels = [c for c in all_channels if c.lower() not in skip]
                joined_any = False
                for ch in all_channels:
                    try: await client.join_chat(f"@{ch}"); joined_any = True; await asyncio.sleep(0.05)
                    except UserAlreadyParticipant: joined_any = True
                    except FloodWait as _fw: await asyncio.sleep(min(getattr(_fw, "value", 1), 2))
                    except: pass
                await asyncio.sleep(0.1)
                verify_clicked = False
                for row in buttons:
                    for btn in row:
                        btn_text = (btn.text or "").strip()
                        if any(k in btn_text for k in ["تحقق", "تأكيد", "انضممت", "تم", "متابعة", "متابعه", "التحقق"]):
                            try:
                                if btn.callback_data:
                                    await client.request_callback_answer(bot_username, target_msg.id, btn.callback_data)
                                elif btn.url:
                                    await self._follow_and_handle_conditions(client, btn.url, name)
                                await asyncio.sleep(0.3); verify_clicked = True; send_time = time.time()
                            except: pass
                            break
                    if verify_clicked: break
                if joined_any:
                    await asyncio.sleep(0.3); send_time = time.time(); continue
                else: break
            result = solve_math_captcha(text)
            if result is not None:
                if await self.click_button_by_text(client, target_msg, bot_username, str(result)):
                    await asyncio.sleep(0.3); send_time = time.time(); continue
            tgt = cap_target(target_msg)
            if tgt.get("doc") or tgt.get("alt") or is_emoji_captcha_text(text):
                ok_e, _lbl = await self._premium_solve(client, bot_username, target_msg, name)
                if ok_e:
                    await asyncio.sleep(0.3); send_time = time.time(); continue
            code = solve_captcha_numbers(text)
            if code:
                if await self.click_button_by_text(client, target_msg, bot_username, code):
                    await asyncio.sleep(0.3); send_time = time.time(); continue
            success_btn = False
            for row in buttons:
                for btn in row:
                    btn_text = (btn.text or "").strip()
                    if any(k in btn_text for k in ["المشاركة", "اشترك", "شارك", "سجل", "تسجيل"]):
                        try:
                            if btn.callback_data:
                                await client.request_callback_answer(bot_username, target_msg.id, btn.callback_data)
                            elif btn.url:
                                await self._follow_and_handle_conditions(client, btn.url, name)
                            await asyncio.sleep(0.3); send_time = time.time(); success_btn = True
                        except: pass
                        break
                if success_btn: break
            if success_btn: continue
            break
    async def mass_execute(self, uid, accs, func, msg=None, label="⚡", batch_size=100, mode="seconds", interval_seconds=5):
        total = len(accs); ok, fail = 0, 0; start = time.time(); cancel_flags[uid] = False
        if mode == "turbo":
            idx = 0
            while idx < total:
                if cancel_flags.get(uid, False):
                    if msg: await msg.edit_text(f"⏹ ألغي\n✅ {ok} | ❌ {fail}")
                    return ok, fail, time.time()-start, True
                batch = accs[idx:idx+16]
                batch_start = time.time()
                async def prep(a):
                    c = await self.get_client(a['user_id'])
                    return c, a['first_name'] or a['phone'] or str(a['user_id'])
                prepped = await asyncio.gather(*[prep(a) for a in batch])
                tasks = [func(c, name) for c, name in prepped if c]
                fail += sum(1 for c, _ in prepped if not c)
                if tasks:
                    results = await asyncio.gather(*tasks)
                    for success, _ in results:
                        if success: ok += 1
                        else: fail += 1
                idx += 16
                if msg:
                    try: await msg.edit_text(f"{label} {min(idx, total)}/{total}\n✅ {ok} | ❌ {fail}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < total:
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False):
                    if msg: await msg.edit_text(f"⏹ ألغي\n✅ {ok} | ❌ {fail}")
                    return ok, fail, time.time()-start, True
                c = await self.get_client(acc['user_id'])
                name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
                if not c:
                    fail += 1
                else:
                    try:
                        success, _ = await func(c, name)
                        if success: ok += 1
                        else: fail += 1
                    except: fail += 1
                if msg:
                    try: await msg.edit_text(f"{label} {i+1}/{total}\n✅ {ok} | ❌ {fail}", reply_markup=cancel_button())
                    except: pass
                if i < total - 1:
                    for _ in range(interval_seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return ok, fail, time.time()-start, False
    async def do_ref(self, client, bot_link, channels, name=""):
        try:
            if channels:
                for ch in channels: await self.join_ch(client, ch)
            link = bot_link.replace("https://t.me/","").replace("http://t.me/","")
            if "?" in link:
                bot_name, param = link.split("?",1)
                bot_name = bot_name.strip()
                start_text = f"/start {param.replace('start=','').strip()}"
            else:
                bot_name = link.strip(); start_text = "/start"
            t0 = time.time()
            await client.send_message(bot_name, start_text)
            await wait_bot_msg(client, bot_name, after_ts=t0, timeout=1.2)
            joined = await self.auto_join_from_bot(client, bot_name, name)
            if joined:
                await asyncio.sleep(0.05)
                try: await client.send_message(bot_name, start_text)
                except Exception: pass
                await asyncio.sleep(0.15)
                await self.auto_join_from_bot(client, bot_name, name)
            return True, f"✅ {name}"
        except: return False, f"❌ {name}"
    async def mass_ref(self, uid, accs, link, channels, msg=None, mode="seconds", interval_seconds=5):
        async def func(c, name): return await self.do_ref(c, link, channels, name)
        return await self.mass_execute(uid, accs, func, msg, "🚀", 100, mode, interval_seconds)
    async def send_reaction(self, client, post_link, emoji, name=""):
        try:
            parts = post_link.replace("https://t.me/","").replace("http://t.me/","").split("/")
            if len(parts) >= 2: chat_username, message_id = parts[0], int(parts[1])
            else: return False
            await client.send_reaction(chat_username, message_id, emoji)
            return True, f"✅ {name}"
        except: return False
    async def mass_reactions_turbo(self, uid, accs, post_link, emoji_list=None, random_emoji=False, msg=None, mode="seconds", interval_seconds=5):
        successful = 0; failed = 0; cancel_flags[uid] = False; start = time.time()
        async def process_acc(acc):
            client = await self.get_client(acc['user_id'])
            if not client: return False
            if random_emoji: emoji = random.choice(SPECIAL_EMOJIS)
            elif emoji_list: emoji = random.choice(emoji_list)
            else: emoji = random.choice(NORMAL_EMOJIS)
            return await self.send_reaction(client, post_link, emoji)
        if mode == "turbo":
            idx = 0
            while idx < len(accs):
                if cancel_flags.get(uid, False): break
                batch = accs[idx:idx+16]
                batch_start = time.time()
                results = await asyncio.gather(*[process_acc(a) for a in batch])
                for r in results:
                    if r: successful += 1
                    else: failed += 1
                idx += 16
                if msg:
                    try: await msg.edit_text(f"⚡🎭 {min(idx, len(accs))}/{len(accs)}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < len(accs):
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False): break
                r = await process_acc(acc)
                if r: successful += 1
                else: failed += 1
                if msg:
                    try: await msg.edit_text(f"🕐🎭 {i+1}/{len(accs)}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                if i < len(accs) - 1:
                    for _ in range(interval_seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return successful, failed, time.time()-start, cancel_flags.get(uid, False)
    async def mass_reactions(self, uid, accs, post_link, emoji=None, random_emoji=False, emoji_list=None, msg=None, mode="seconds", interval_seconds=5):
        return await self.mass_reactions_turbo(uid, accs, post_link, emoji_list=emoji_list, random_emoji=random_emoji, msg=msg, mode=mode, interval_seconds=interval_seconds)
    async def mass_comment_multi(self, uid, accs, channel_id, msg_id, words, mode="seconds", interval_seconds=5, msg=None):
        successful = 0; failed = 0
        cancel_flags[uid] = False
        start = time.time()
        total = len(accs)
        async def process_one(acc):
            client = await self.get_client(acc['user_id'])
            name = acc['first_name'] or str(acc['user_id'])
            if not client:
                return False, name, "جلسة غير شغالة"
            try:
                await client.join_chat(channel_id)
                await asyncio.sleep(0.05)
            except UserAlreadyParticipant: pass
            except Exception: pass
            word = random.choice(words)
            try:
                success = await post_comment(client, channel_id, msg_id, word, name)
            except Exception as e:
                return False, name, f"استثناء {type(e).__name__}"
            return success, name, word
        if mode == "turbo":
            idx = 0
            while idx < total:
                if cancel_flags.get(uid, False): break
                batch = accs[idx:idx+16]
                batch_start = time.time()
                results = await asyncio.gather(*[process_one(a) for a in batch])
                for success, name, info in results:
                    if success:
                        successful += 1
                        await send_log(f"✅ [{name}] نُشر: `{info}`", silent=True)
                    else:
                        failed += 1
                        await send_log(f"❌ [{name}] {info}", silent=True)
                idx += 16
                if msg:
                    try: await msg.edit_text(f"⚡💬 {idx}/{total}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < total:
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False): break
                success, name, info = await process_one(acc)
                if success:
                    successful += 1
                    await send_log(f"✅ [{name}] نُشر: `{info}`", silent=True)
                else:
                    failed += 1
                    await send_log(f"❌ [{name}] {info}", silent=True)
                if msg:
                    try: await msg.edit_text(f"🕐💬 {i+1}/{total}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                if i < total - 1:
                    for _ in range(interval_seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return successful, failed, time.time() - start, cancel_flags.get(uid, False)
    async def mass_comment_single(self, uid, accs, channel_id, msg_id, word, mode="seconds", interval_seconds=5, msg=None):
        successful = 0; failed = 0
        cancel_flags[uid] = False
        start = time.time()
        total = len(accs)
        async def process_one(acc):
            client = await self.get_client(acc['user_id'])
            name = acc['first_name'] or str(acc['user_id'])
            if not client:
                return False, name, "جلسة غير شغالة"
            try:
                await client.join_chat(channel_id)
                await asyncio.sleep(0.05)
            except UserAlreadyParticipant: pass
            except Exception: pass
            try:
                success = await post_comment(client, channel_id, msg_id, word, name)
            except Exception as e:
                return False, name, f"استثناء {type(e).__name__}"
            return success, name, word
        if mode == "turbo":
            idx = 0
            while idx < total:
                if cancel_flags.get(uid, False): break
                batch = accs[idx:idx+16]
                batch_start = time.time()
                results = await asyncio.gather(*[process_one(a) for a in batch])
                for success, name, info in results:
                    if success:
                        successful += 1
                        await send_log(f"✅ [{name}] نُشر: `{info}`", silent=True)
                    else:
                        failed += 1
                        await send_log(f"❌ [{name}] {info}", silent=True)
                idx += 16
                if msg:
                    try: await msg.edit_text(f"⚡💬 {idx}/{total}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                elapsed = time.time() - batch_start
                if elapsed < TURBO_PAUSE and idx < total:
                    await asyncio.sleep(TURBO_PAUSE - elapsed)
        else:
            for i, acc in enumerate(accs):
                if cancel_flags.get(uid, False): break
                success, name, info = await process_one(acc)
                if success:
                    successful += 1
                    await send_log(f"✅ [{name}] نُشر: `{info}`", silent=True)
                else:
                    failed += 1
                    await send_log(f"❌ [{name}] {info}", silent=True)
                if msg:
                    try: await msg.edit_text(f"🕐💬 {i+1}/{total}\n✅ {successful} | ❌ {failed}", reply_markup=cancel_button())
                    except: pass
                if i < total - 1:
                    for _ in range(interval_seconds):
                        if cancel_flags.get(uid, False): break
                        await asyncio.sleep(1)
        return successful, failed, time.time() - start, cancel_flags.get(uid, False)
    async def clean_account_fast(self, client, name=""):
        left_count = 0; failed_count = 0
        try:
            dialogs = []
            async for dialog in client.get_dialogs():
                if dialog.chat.type in [ChatType.CHANNEL, ChatType.SUPERGROUP, ChatType.GROUP]: dialogs.append(dialog.chat.id)
            if dialogs:
                results = await asyncio.gather(*[client.leave_chat(chat_id) for chat_id in dialogs], return_exceptions=True)
                for r in results:
                    if isinstance(r, Exception): failed_count += 1
                    else: left_count += 1
            return True, left_count, failed_count
        except: return False, left_count, failed_count
    async def mass_clean_accounts_turbo(self, uid, accs, msg=None):
        successful = 0; failed = 0; total_left = 0; total_failed = 0
        cancel_flags[uid] = False; start = time.time()
        for i in range(0, len(accs), 50):
            if cancel_flags.get(uid, False): break
            batch = accs[i:i+50]
            async def process_acc(acc):
                client = await self.get_client(acc['user_id'])
                if not client: return None
                return await self.clean_account_fast(client)
            results = await asyncio.gather(*[process_acc(acc) for acc in batch])
            for result in results:
                if result is None: failed += 1
                else:
                    success, left_count, fail_count = result
                    if success: successful += 1; total_left += left_count; total_failed += fail_count
                    else: failed += 1
            if msg:
                try: await msg.edit_text(f"🧹⚡ {successful}/{len(accs)}", reply_markup=cancel_button())
                except: pass
        return successful, failed, total_left, total_failed, time.time()-start, cancel_flags.get(uid, False)
    async def turbo_join(self, uid, channels, msg=None):
        accs = db.all_acc()
        if not accs: return 0, 0, 0
        ok, fail = 0, 0; start = time.time()
        for ch in channels:
            ch = ch.strip()
            if not ch.startswith("@"): ch = "@" + ch
            clients = []
            for acc in accs:
                client = await self.get_client(acc['user_id'])
                if client: clients.append(client)
            results = await asyncio.gather(*[self.join_ch(client, ch) for client in clients])
            for success in results:
                if success: ok += 1
                else: fail += 1
        return ok, fail, time.time()-start
    async def check_spam(self, bot_client, msg, uid=None):
        accs = db.all_acc()
        if not accs: await msg.edit_text("❌ لا حسابات"); return
        ok_count = banned_count = 0
        for acc in accs:
            client = await self.get_client(acc['user_id'])
            if not client: banned_count += 1; continue
            try:
                await client.send_message("SpamBot", "/start"); await asyncio.sleep(0.3)
                async for spam_msg in client.get_chat_history("SpamBot", limit=1):
                    if spam_msg.text:
                        if "رائع" in spam_msg.text or "free" in spam_msg.text.lower(): ok_count += 1
                        else: banned_count += 1
            except: banned_count += 1
        await msg.edit_text(f"🔍 ✅ {ok_count} | ⚠️ {banned_count}", reply_markup=menu(uid or OWNER_ID))
    async def get_otp_for_account(self, acc):
        client = await self.get_client(acc['user_id'])
        if not client: return False, "الحساب غير شغال", None
        otp_code = None; two_step = acc.get('two_step', '')
        try:
            async for dialog in client.get_dialogs(limit=20):
                if dialog.chat.type == ChatType.PRIVATE:
                    try:
                        async for msg in client.get_chat_history(dialog.chat.id, limit=15):
                            if msg.text:
                                for pat in [r'(?:login code|code|otp|رمز)[:\s]*(\d{5,6})', r'\b(\d{5,6})\b']:
                                    m = re.search(pat, msg.text, re.IGNORECASE)
                                    if m: otp_code = m.group(1); break
                                if otp_code: break
                    except: pass
                if otp_code: break
            if otp_code: return True, otp_code, two_step
            return False, "لا يوجد رمز OTP", two_step
        except Exception as e: return False, str(e), two_step

am = AM()
# ═══ نهاية الجزء 3 ═══
# ═══ بداية الجزء 4 ═══

states = {}; tmp = {}

def cancel_button():
    return InlineKeyboardMarkup([[KbBtn("⏹ إلغاء", callback_data="cancel_op", style="danger")]])

def mode_menu():
    return InlineKeyboardMarkup([
        [KbBtn("🕐 رشق بثواني (1-60)", callback_data="mode_seconds", style="primary")],
        [KbBtn("⚡ رشق فائق (16/ثانية)", callback_data="mode_turbo", style="success")],
        [KbBtn("❌ إلغاء", callback_data="cancel_op", style="danger")],
    ])

def menu(uid):
    btns = [
        [KbBtn("👤 الحسابات", callback_data="menu_acc", style="primary")],
        [KbBtn("🚀 رشق إحالات", callback_data="menu_ref", style="primary")],
        [KbBtn("🗳 تصويتات السراب وتناهيد ✨", callback_data="menu_vote", style="primary")],
        [KbBtn("🎰 رشق روليتات + تعليقات", callback_data="menu_roulette", style="primary")],
        [KbBtn("🎭 التفاعلات", callback_data="menu_react", style="primary")],
        [KbBtn("🛠 أدوات", callback_data="menu_tools", style="primary")],
    ]
    if is_owner(uid):
        btns.append([KbBtn("👑 المشرفين", callback_data="admin_manage", style="primary")])
        btns.append([KbBtn("📢 اللوق", callback_data="log_menu", style="primary")])
    btns.append([KbBtn("❌ حذف الجميع", callback_data="delete_all", style="danger")])
    return InlineKeyboardMarkup(btns)

def menu_acc():
    return InlineKeyboardMarkup([
        [KbBtn("➕ إضافة حساب", callback_data="add", style="success"), KbBtn("👤 عرض الحسابات", callback_data="list", style="primary")],
        [KbBtn("🗑 حذف حساب", callback_data="del_menu", style="danger")],
        [KbBtn("🔑 جلب OTP", callback_data="otp", style="primary")],
        [KbBtn("📂 استيراد جلسات ملفات", callback_data="import_files", style="success")],
        [KbBtn("📥 استيراد JSON", callback_data="import_s", style="success"), KbBtn("📤 تصدير JSON", callback_data="export_json", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def import_done_menu():
    return InlineKeyboardMarkup([
        [KbBtn("✅ تم", callback_data="imp_done", style="success")],
        [KbBtn("🔙 رجوع للحسابات", callback_data="menu_acc", style="primary")],
    ])

def del_accounts_menu(page=0):
    accs = db.all_acc()
    if not accs: return None, 0
    per_page = 10
    total_pages = (len(accs) + per_page - 1) // per_page
    page = max(0, min(page, total_pages - 1))
    start_idx = page * per_page; end_idx = min(start_idx + per_page, len(accs))
    btns = []
    for acc in accs[start_idx:end_idx]:
        name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
        btns.append([KbBtn(f"🗑 {name}", callback_data=f"delacc_{acc['id']}", style="danger")])
    nav_btns = []
    if page > 0: nav_btns.append(KbBtn("⬅️", callback_data=f"delpage_{page-1}", style="primary"))
    if page < total_pages - 1: nav_btns.append(KbBtn("➡️", callback_data=f"delpage_{page+1}", style="primary"))
    if nav_btns: btns.append(nav_btns)
    btns.append([KbBtn("🔙 رجوع", callback_data="menu_acc", style="primary")])
    return InlineKeyboardMarkup(btns), page

def confirm_delete_menu(acc_id):
    return InlineKeyboardMarkup([
        [KbBtn("✅ نعم، احذف", callback_data=f"confirmdel_{acc_id}", style="danger")],
        [KbBtn("❌ لا، رجوع", callback_data="del_menu", style="primary")],
    ])

def menu_ref():
    return InlineKeyboardMarkup([
        [KbBtn("🚀 رشق عادي", callback_data="ref", style="primary"), KbBtn("⚡ رشق فائق", callback_data="ref_turbo", style="primary")],
        [KbBtn("🔐 رشق بكابتشا", callback_data="ref_captcha", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def menu_vote():
    return InlineKeyboardMarkup([
        [KbBtn("🛡 رشق بكابتشا قوية", callback_data="strong_captcha", style="danger")],
        [KbBtn("🔥 رشق تصويتات تناهيد", callback_data="vote_strong", style="danger")],
        [KbBtn("🗳 تصويت عادي", callback_data="vote", style="primary"), KbBtn("⚡ تصويت فائق", callback_data="vote_fast", style="primary")],
        [KbBtn("🖼 رشق أصوات بصور", callback_data="vote_images", style="success")],
        [KbBtn("🚀 رشق أصوات بصور (كابتشا يدوي)", callback_data="vote_images_manual", style="success")],
        [KbBtn("⏰ تصويت بمدة", callback_data="vote_scheduled", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def menu_roulette():
    return InlineKeyboardMarkup([
        [KbBtn("🎰 رشق روليت مع شرط", callback_data="roulette", style="primary")],
        [KbBtn("💬 رشق تعليقات متعددة", callback_data="comment_multi", style="primary")],
        [KbBtn("💬 رشق تعليق واحد", callback_data="comment_single", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def menu_react():
    return InlineKeyboardMarkup([
        [KbBtn("🎭 تفاعل عادي", callback_data="react_normal", style="primary"), KbBtn("⚡ تفاعل فائق", callback_data="react_turbo", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def menu_tools():
    return InlineKeyboardMarkup([
        [KbBtn("📢 رشق قنوات", callback_data="join_ch", style="primary")],
        [KbBtn("📸 نشر قصص", callback_data="stories", style="success")],
        [KbBtn("🧹 تنظيف الحسابات", callback_data="clean_accounts", style="danger")],
        [KbBtn("🛡 فحص سبام", callback_data="spam_check", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def admin_manage_menu():
    return InlineKeyboardMarkup([
        [KbBtn("➕ إضافة مشرف", callback_data="admin_add", style="success")],
        [KbBtn("📋 قائمة المشرفين", callback_data="admin_list", style="primary")],
        [KbBtn("🗑 حذف مشرف", callback_data="admin_remove", style="danger")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def log_menu():
    current = db.get_log_chat()
    status = f"`{current}`" if current else "❌ غير مربوط"
    return InlineKeyboardMarkup([
        [KbBtn(f"📍 الحالة: {status}", callback_data="noop", style="primary")],
        [KbBtn("🧪 اختبار", callback_data="log_test", style="success"), KbBtn("🗑 إلغاء الربط", callback_data="log_unlink", style="danger")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
    ])

def duration_menu():
    return InlineKeyboardMarkup([
        [KbBtn("⏱ دقائق", callback_data="dur_minutes", style="primary"), KbBtn("⏰ ساعات", callback_data="dur_hours", style="primary")],
        [KbBtn("📅 أيام", callback_data="dur_days", style="primary"), KbBtn("📅 أسابيع", callback_data="dur_weeks", style="primary")],
        [KbBtn("📅 شهور", callback_data="dur_months", style="primary"), KbBtn("♾ دائم", callback_data="dur_forever", style="success")],
    ])

def otp_accounts_menu(page=0):
    accs = db.all_acc()
    if not accs: return None, 0
    per_page = 10
    total_pages = (len(accs) + per_page - 1) // per_page
    page = max(0, min(page, total_pages - 1))
    start_idx = page * per_page; end_idx = min(start_idx + per_page, len(accs))
    btns = []
    for acc in accs[start_idx:end_idx]:
        name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
        btns.append([KbBtn(f"👤 {name}", callback_data=f"otp_acc_{acc['id']}", style="primary")])
    nav_btns = []
    if page > 0: nav_btns.append(KbBtn("⬅️", callback_data=f"otp_page_{page-1}", style="primary"))
    if page < total_pages - 1: nav_btns.append(KbBtn("➡️", callback_data=f"otp_page_{page+1}", style="primary"))
    if nav_btns: btns.append(nav_btns)
    btns.append([KbBtn("🔙 رجوع", callback_data="main", style="primary")])
    return InlineKeyboardMarkup(btns), page

async def start_msg(c, m):
    uid = m.from_user.id
    if not db.is_admin(uid): return await m.reply("⛔ غير مصرح")
    db.check_expired(); cancel_flags[uid] = True; states.pop(uid, None); tmp.pop(uid, None)
    text = (
        "<b>╔══════════════════════╗</b>\n"
        "<b>   🤖 بوت رشق الإحالات</b>\n"
        "<b>╚══════════════════════╝</b>\n\n"
        f"<blockquote>👥 <b>الحسابات:</b> <code>{db.count()}</code>\n"
        f"👑 <b>المالك:</b> <code>{OWNER_ID}</code>\n"
        f"⚡ <b>الحالة:</b> <i>يعمل ✅</i></blockquote>\n\n"
        "<b>📋 اختر القسم المطلوب من الأسفل 👇</b>"
    )
    await m.reply(text, reply_markup=menu(uid))

async def l_command(c, m):
    uid = m.from_user.id
    if not db.is_admin(uid): return await m.reply("⛔ غير مصرح")
    parts = m.text.split()
    if len(parts) < 2: return await m.reply("📝 `/l @BotUsername`")
    bot = parts[1].strip(); msg = await m.reply(f"🔍 فحص {bot}...")
    accs = db.all_acc(); active = inactive = 0
    for acc in accs:
        client = await am.get_client(acc['user_id'])
        if client:
            try: await client.send_message(bot, "/start"); active += 1
            except: inactive += 1
        else: inactive += 1
    await msg.edit_text(f"🔍 **{bot}**\n✅ {active} | ❌ {inactive}", reply_markup=menu(uid))

async def spam_command(c, m):
    uid = m.from_user.id
    if not db.is_admin(uid): return await m.reply("⛔ غير مصرح")
    msg = await m.reply("🛡 جاري فحص السبام...")
    await am.check_spam(c, msg, uid)

async def cb_handler(c, cb):
    uid = cb.from_user.id
    if not db.is_admin(uid): return await _safe_answer_cb(cb, "⛔ غير مصرح", show_alert=True)
    # ⚡ جواب فوري: الزر ما يضل "يفرفر" عند المستخدم
    await _safe_answer_cb(cb)
    d = cb.data; mu = menu(uid)

    if d == "cancel_op": cancel_flags[uid] = True; await _safe_answer_cb(cb, "⏹"); return
    elif d in ("resend_code", "call_code"):
        data = tmp.get(uid)
        if not data or not data.get("client"):
            return await _safe_answer_cb(cb, "❌ ابدأ من جديد: ➕ إضافة حساب", show_alert=True)
        try: await _safe_answer_cb(cb, "⏳")
        except Exception: pass
        if d == "call_code":
            old_c = data.get("client")
            try: await old_c.stop()
            except Exception: pass
            r = await am.send_code(data["phone"], force_call=True)
            if not r.get("ok"):
                states[uid] = "code"
                return await cb.message.edit_text(r.get("err", "❌"), reply_markup=code_menu())
            tmp[uid] = {"client": r["client"], "phone": data["phone"], "hash": r["hash"]}
            states[uid] = "code"
            return await cb.message.edit_text(code_screen_text(data["phone"], r), reply_markup=code_menu())
        r = await am.resend_code(data["client"], data["phone"], data["hash"])
        if not r.get("ok"):
            states[uid] = "code"
            return await cb.message.edit_text(r.get("err", "❌"), reply_markup=code_menu())
        data["hash"] = r["hash"]; tmp[uid] = data; states[uid] = "code"
        await cb.message.edit_text(code_screen_text(data["phone"], r), reply_markup=code_menu())

    # ═══ اختيار إجابة كابتشا يدوي ═══
    if d.startswith("capans_"):
        if not is_owner(uid):
            return await _safe_answer_cb(cb, "🔒", show_alert=True)
        clicked_key = (cb.message.chat.id, cb.message.id)
        if clicked_key in pending_captchas:
            pending_captchas[clicked_key]["result"] = d
            await _safe_answer_cb(cb, "✅ تم الاختيار")
            print(f"[DEBUG] كابتشا {clicked_key}: اخترت {d}")
        else:
            await _safe_answer_cb(cb, "⚠️ خلصت", show_alert=True)
        return

    if d == "main": await cb.message.edit_text("📋:", reply_markup=mu)
    elif d == "noop": await _safe_answer_cb(cb, "📋", show_alert=True)
    elif d == "menu_acc": await cb.message.edit_text("👤 **الحسابات**\n\nاختر:", reply_markup=menu_acc())
    elif d == "menu_ref": await cb.message.edit_text("🚀 **رشق إحالات**\n\nاختر:", reply_markup=menu_ref())
    elif d == "menu_vote": await cb.message.edit_text("🗳 **تصويتات**\n\nاختر:", reply_markup=menu_vote())
    elif d == "menu_roulette": await cb.message.edit_text("🎰 **رشق روليتات + تعليقات**\n\nاختر:", reply_markup=menu_roulette())
    elif d == "menu_react": await cb.message.edit_text("🎭 **التفاعلات**\n\nاختر:", reply_markup=menu_react())
    elif d == "menu_tools": await cb.message.edit_text("🛠 **أدوات**\n\nاختر:", reply_markup=menu_tools())

    # ═══ حذف حساب ═══
    elif d == "del_menu":
        if db.count() == 0: return await cb.message.edit_text("❌ لا توجد حسابات", reply_markup=menu_acc())
        m, page = del_accounts_menu(0)
        await cb.message.edit_text("🗑 **اختر حساب للحذف:**", reply_markup=m)
    elif d.startswith("delpage_"):
        page = int(d.split("_")[1])
        m, _ = del_accounts_menu(page)
        await cb.message.edit_text("🗑 **اختر حساب للحذف:**", reply_markup=m)
    elif d.startswith("delacc_"):
        acc_id = int(d.split("_")[1])
        acc = db.get_by_id(acc_id)
        if not acc: return await _safe_answer_cb(cb, "❌ غير موجود", show_alert=True)
        name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
        await cb.message.edit_text(
            f"⚠️ **تأكيد الحذف**\n\n"
            f"👤 الاسم: `{name}`\n"
            f"📱 الهاتف: `{acc.get('phone') or 'بدون'}`\n"
            f"🆔 الآيدي: `{acc['user_id']}`\n\n"
            f"هل تريد حذف الحساب؟",
            reply_markup=confirm_delete_menu(acc_id)
        )
    elif d.startswith("confirmdel_"):
        acc_id = int(d.split("_")[1])
        acc = db.get_by_id(acc_id)
        if not acc: return await _safe_answer_cb(cb, "❌", show_alert=True)
        name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
        uid_acc = acc['user_id']
        am.clients.pop(uid_acc, None)
        am.remove_account_session(uid_acc)
        db.del_acc(acc_id)
        await send_log(f"🗑 **حذف حساب**\n👤 {name}\n🆔 `{uid_acc}`\nبواسطة: `{uid}`")
        await cb.message.edit_text(f"✅ **تم حذف الحساب**\n👤 {name}", reply_markup=menu_acc())

    # ═══ الوضع (ثواني/فائق) ═══
    elif d == "mode_seconds":
        tmp[uid]['rush_mode'] = 'seconds'
        states[uid] = "rush_seconds"
        await cb.message.edit_text("🕐 **أرسل عدد الثواني (1-60):**")
    elif d == "mode_turbo":
        tmp[uid]['rush_mode'] = 'turbo'
        nxt = tmp[uid].get('next_after_mode')
        states.pop(uid, None)
        if nxt == "comment_multi":
            states[uid] = "comment_multi_words"
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n📝 أرسل الكلمات (كل كلمة بسطر):")
        elif nxt == "comment_single":
            states[uid] = "comment_single_word"
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n📝 أرسل الكلمة:")
        elif nxt == "react":
            states[uid] = "react_emoji"
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🎭 أرسل الرموز أو `عشوائي`:")
        elif nxt == "roulette":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🎰 جاري...")
            await run_roulette(uid, cb.message, 0)
        elif nxt == "vote":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🗳 جاري...")
            await run_vote(uid, cb.message, 0)
        elif nxt == "vote_images":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🖼 جاري...")
            await run_vote_images(uid, cb.message, 0)
        elif nxt == "vote_images_manual":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🚀 جاري...")
            await run_vote_images_manual(uid, cb.message, 0)
        elif nxt == "vote_strong":
            await cb.message.edit_text("⚡ **الوضع الفائق مُفعّل**\n\n🔥 رشق تصويتات تناهيد جاري...")
            await run_vote_strong(uid, cb.message, 0)
        elif nxt == "ref":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🚀 جاري...")
            await run_ref(uid, cb.message, 0)
        else:
            await cb.message.edit_text("❌ خطأ: لا يوجد عملية محددة")

    # ═══ اللوق ═══
    elif d == "log_menu":
        if not is_owner(uid): return await _safe_answer_cb(cb, "🔒", show_alert=True)
        await cb.message.edit_text("📢 **إعدادات اللوق**\n\nلربط: أرسل `/setlog` في القروب", reply_markup=log_menu())
    elif d == "log_test":
        if not is_owner(uid): return await _safe_answer_cb(cb, "🔒", show_alert=True)
        name, username = await get_user_info(uid)
        await send_log(f"🧪 **تجربة اللوق**\n👤 {name} | {username}\n⏰ `{datetime.now().strftime('%H:%M:%S')}`")
        await _safe_answer_cb(cb, "✅ تم الإرسال", show_alert=True)
    elif d == "log_unlink":
        if not is_owner(uid): return await _safe_answer_cb(cb, "🔒", show_alert=True)
        db.set_setting("log_chat_id", "")
        await cb.message.edit_text("✅ **تم إلغاء الربط**", reply_markup=log_menu())

    elif d == "delete_all":
        db.del_all()
        name, username = await get_user_info(uid)
        await send_log(f"🗑 **حذف جميع الحسابات**\n👤 {name} | {username}")
        await cb.message.edit_text("🗑 **تم حذف جميع الحسابات!**", reply_markup=menu(uid))
    elif d == "add": states[uid] = "phone"; await cb.message.edit_text("📱 أرسل رقم الهاتف:", reply_markup=menu_acc())
    elif d == "list":
        accs = db.all_acc()
        txt = f"👤 **{len(accs)} حساب**\n\n" + "\n".join([f"{i}. {a['first_name'] or 'بدون'}" for i, a in enumerate(accs, 1)]) if accs else "❌ لا توجد حسابات"
        await cb.message.edit_text(txt, reply_markup=menu_acc())
    elif d == "otp":
        if db.count() == 0: return await cb.message.edit_text("❌ لا توجد حسابات", reply_markup=menu_acc())
        otp_menu, page = otp_accounts_menu(0)
        await cb.message.edit_text(f"🔑 **اختر الحساب:**", reply_markup=otp_menu)
    elif d.startswith("otp_page_"):
        page = int(d.split("_")[2]); otp_menu, current_page = otp_accounts_menu(page)
        await cb.message.edit_text(f"🔑 **اختر الحساب:**", reply_markup=otp_menu)
    elif d.startswith("otp_acc_"):
        acc_id = int(d.split("_")[2]); acc = db.get_by_id(acc_id)
        if not acc: return await _safe_answer_cb(cb, "❌", show_alert=True)
        name = acc['first_name'] or acc['phone'] or str(acc['user_id'])
        phone = acc['phone'] or 'بدون'; user_id = acc['user_id'] or 'غير معروف'
        username = acc['username'] or 'بدون'; two_step = acc.get('two_step', '')
        info_text = f"👤 **معلومات الحساب**\n\n📱 الرقم: {phone}\n👤 الاسم: {name}\n🆔 الآيدي: {user_id}\n📝 اليوزر: @{username}\n"
        if two_step: info_text += f"🔐 2FA: {two_step}\n"
        kb = InlineKeyboardMarkup([
            [KbBtn("🔑 جلب OTP", callback_data=f"get_otp_{acc_id}", style="success")],
            [KbBtn("➡️ الحساب التالي", callback_data=f"next_acc_{acc_id}", style="primary")],
            [KbBtn("🔙 رجوع", callback_data="otp", style="primary")]
        ])
        await cb.message.edit_text(info_text, reply_markup=kb)
    elif d.startswith("next_acc_"):
        current_id = int(d.split("_")[2]); accs = db.all_acc()
        if not accs: return await _safe_answer_cb(cb, "❌", show_alert=True)
        next_acc = None; found_current = False
        for acc in accs:
            if found_current: next_acc = acc; break
            if acc['id'] == current_id: found_current = True
        if not next_acc: next_acc = accs[0]
        name = next_acc['first_name'] or next_acc['phone'] or str(next_acc['user_id'])
        phone = next_acc['phone'] or 'بدون'; user_id = next_acc['user_id'] or 'غير معروف'
        username = next_acc['username'] or 'بدون'; two_step = next_acc.get('two_step', '')
        info_text = f"👤 **معلومات الحساب**\n\n📱 الرقم: {phone}\n👤 الاسم: {name}\n🆔 الآيدي: {user_id}\n📝 اليوزر: @{username}\n"
        if two_step: info_text += f"🔐 2FA: {two_step}\n"
        kb = InlineKeyboardMarkup([
            [KbBtn("🔑 جلب OTP", callback_data=f"get_otp_{next_acc['id']}", style="success")],
            [KbBtn("➡️ الحساب التالي", callback_data=f"next_acc_{next_acc['id']}", style="primary")],
            [KbBtn("🔙 رجوع", callback_data="otp", style="primary")]
        ])
        await cb.message.edit_text(info_text, reply_markup=kb)
    elif d.startswith("get_otp_"):
        acc_id = int(d.split("_")[2]); acc = db.get_by_id(acc_id)
        if not acc: return await _safe_answer_cb(cb, "❌", show_alert=True)
        msg = await cb.message.edit_text("🔑 جاري جلب OTP...")
        success, result, two_step = await am.get_otp_for_account(acc)
        name = acc['first_name'] or acc['phone'] or str(acc['user_id']); phone = acc['phone'] or 'بدون'
        if success:
            text = f"✅ **{name}**\n📱 {phone}\n🔑 **رمز OTP:** `{result}`\n\n"
            if two_step: text += f"🔐 **2FA:** `{two_step}`\n"
        else:
            text = f"❌ **{name}**\n📱 {phone}\n{result}\n"
            if two_step: text += f"🔐 **2FA:** `{two_step}`\n"
        kb = InlineKeyboardMarkup([
            [KbBtn("🔑 جلب مرة أخرى", callback_data=f"get_otp_{acc_id}", style="primary")],
            [KbBtn("➡️ الحساب التالي", callback_data=f"next_acc_{acc_id}", style="primary")],
            [KbBtn("🔙 رجوع", callback_data="otp", style="primary")]
        ])
        await msg.edit_text(text, reply_markup=kb)

    # ═══ روابط الأقسام ═══
    elif d == "ref": states[uid] = "ref_link"; tmp[uid] = {}; await cb.message.edit_text("🚀 أرسل رابط البوت:")
    elif d == "ref_turbo": states[uid] = "ref_link"; tmp[uid] = {}; await cb.message.edit_text("⚡ أرسل رابط البوت:")
    elif d == "ref_captcha":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_ref())
        states[uid] = "ref_link"; tmp[uid] = {"mode": "captcha"}; await cb.message.edit_text("🚀🔐 أرسل رابط البوت:")

    elif d == "join_ch":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_tools())
        states[uid] = "channels"; await cb.message.edit_text("📢 أرسل يوزرات القنوات:")

    # ═══ نشر قصص ═══
    elif d == "stories":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_tools())
        states[uid] = "story_channel"; tmp[uid] = {}
        await cb.message.edit_text("📸 **نشر قصص**\n\nأرسل رابط القناة اللي فيها الفيديوهات:")

    elif d == "vote":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_channel"; tmp[uid] = {}; await cb.message.edit_text("🗳 أرسل يوزر القناة:")
    elif d == "vote_fast":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_channel"; tmp[uid] = {"mode": "fast"}; await cb.message.edit_text("🗳⚡ أرسل يوزر القناة:")
    elif d == "vote_strong":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_channel"; tmp[uid] = {"mode": "strong"}
        await cb.message.edit_text("🔥 **رشق تصويتات تناهيد**\n\n🗳 أرسل يوزر القناة:")
    elif d == "strong_captcha":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_channel"; tmp[uid] = {"mode": "strong"}
        await cb.message.edit_text("🛡 **رشق بكابتشا قوية**\n\n🗳 أرسل يوزر القناة:")
    elif d == "vote_scheduled":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_channel"; tmp[uid] = {"mode": "scheduled"}; await cb.message.edit_text("🗳⏰ أرسل يوزر القناة:")
    elif d == "vote_images":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_images_channel"; tmp[uid] = {}
        await cb.message.edit_text("🖼 **رشق أصوات بصور**\n\n🗳 أرسل يوزر القناة:")
    elif d == "vote_images_manual":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_vote())
        states[uid] = "vote_images_manual_channel"; tmp[uid] = {}
        await cb.message.edit_text("🚀 **رشق أصوات بصور (كابتشا يدوي)**\n\n🗳 أرسل يوزر القناة:")

    elif d == "roulette":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_roulette())
        states[uid] = "roulette_link"; tmp[uid] = {}; await cb.message.edit_text("🎰 أرسل رابط رسالة الروليت:")
    elif d == "comment_multi":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_roulette())
        states[uid] = "comment_multi_link"; tmp[uid] = {}; await cb.message.edit_text("💬 أرسل رابط الرسالة:")
    elif d == "comment_single":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_roulette())
        states[uid] = "comment_single_link"; tmp[uid] = {}; await cb.message.edit_text("💬 أرسل رابط الرسالة:")
    elif d == "react_normal":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_react())
        states[uid] = "react_link"; tmp[uid] = {}; await cb.message.edit_text("🎭 أرسل رابط المنشور:")
    elif d == "react_turbo":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_react())
        states[uid] = "react_link"; tmp[uid] = {}; await cb.message.edit_text("🎭⚡ أرسل رابط المنشور:")
    elif d == "clean_accounts":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_tools())
        accs = db.all_acc(); msg = await cb.message.edit_text("🧹⚡ جاري تنظيف...", reply_markup=cancel_button())
        ok, fail, total_left, total_failed, elapsed, cancelled = await am.mass_clean_accounts_turbo(uid, accs, msg)
        await msg.edit_text(f"🧹⚡ **تم!**\n✅ {ok}\n📤 {total_left}\n❌ {fail}", reply_markup=menu_tools())
    elif d == "import_s": states[uid] = "import_file"; await cb.message.edit_text("📥 أرسل ملف JSON:")
    elif d == "import_files":
        states[uid] = "import_sess"; tmp.pop(uid, None)
        await cb.message.edit_text(
            "📂 **استيراد جلسات من ملفات**\n\n"
            "ابعت لي دلوقتي:\n"
            "• ملف `.session` (Telethon أو Pyrogram)\n"
            "• أو ملف `.zip` جواه جلسات كتير\n"
            "• أو ملف JSON بتصدير البوت\n\n"
            "تقدر تبعت كذا ملف ورا بعض، وأنا أضيفهم كلهم وأشغلهم على طول.\n"
            "لما تخلص اضغط ✅ تم.",
            reply_markup=InlineKeyboardMarkup([[KbBtn("✅ تم", callback_data="imp_done", style="primary")]])
        )
    elif d == "imp_done":
        states.pop(uid, None); tmp.pop(uid, None)
        await cb.message.edit_text(f"👤 **الحسابات**\n\n📊 إجمالي الحسابات: {db.count()}", reply_markup=menu_acc())
    elif d == "export_json":
        msg = await cb.message.edit_text("⏳..."); ok, path, cnt = export_sessions_json()
        if ok: await cb.message.reply_document(path, caption=f"✅ {cnt}"); await msg.edit_text(f"✅ {cnt}", reply_markup=menu_acc())
    elif d == "spam_check":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_tools())
        msg = await cb.message.edit_text("🛡 جاري فحص السبام...")
        await am.check_spam(c, msg, uid)
    elif d == "admin_manage":
        if not is_owner(uid): return await _safe_answer_cb(cb, "🔒", show_alert=True)
        await cb.message.edit_text("👑 **إدارة المشرفين**", reply_markup=admin_manage_menu())
    elif d == "admin_add":
        if not is_owner(uid): return await _safe_answer_cb(cb, "🔒", show_alert=True)
        states[uid] = "admin_add_id"; await cb.message.edit_text("👑 أرسل ايدي المشرف:")
    elif d == "admin_list":
        admins = db.all_admins(); txt = "👑 **المشرفين:**\n\n"
        for a in admins:
            role = "👑 مالك" if is_owner(a['user_id']) else "👤 مشرف"
            exp = a['expiry_date'][:16] if a['expiry_date'] else "♾ دائم"
            txt += f"• `{a['user_id']}` - {role} | {exp}\n"
        await cb.message.edit_text(txt, reply_markup=admin_manage_menu())
    elif d == "admin_remove":
        admins = db.all_admins()
        btns = [[KbBtn(f"🗑 {a['user_id']}", callback_data=f"admin_del_{a['user_id']}", style="danger")] for a in admins if not is_owner(a['user_id'])]
        btns.append([KbBtn("🔙 رجوع", callback_data="admin_manage", style="primary")])
        await cb.message.edit_text("اختر:", reply_markup=InlineKeyboardMarkup(btns))
    elif d.startswith("admin_del_"):
        db.remove_admin(int(d.split("_")[2])); await cb.message.edit_text("✅", reply_markup=admin_manage_menu())
    elif d == "dur_forever":
        new_id = tmp.get(uid, {}).get("admin_id")
        if new_id:
            db.add_admin(new_id, None, uid); await cb.message.edit_text(f"✅ دائم", reply_markup=admin_manage_menu())
        else: await _safe_answer_cb(cb, "❌", show_alert=True)
        tmp.pop(uid, None); states.pop(uid, None)
    elif d == "dur_minutes": states[uid] = "dur_input"; tmp[uid] = {'dur_unit': "minute"}; await cb.message.edit_text("⏱ أرسل عدد الدقائق:")
    elif d == "dur_hours": states[uid] = "dur_input"; tmp[uid] = {'dur_unit': "hour"}; await cb.message.edit_text("⏰ أرسل عدد الساعات:")
    elif d == "dur_days": states[uid] = "dur_input"; tmp[uid] = {'dur_unit': "day"}; await cb.message.edit_text("📅 أرسل عدد الأيام:")
    elif d == "dur_weeks": states[uid] = "dur_input"; tmp[uid] = {'dur_unit': "week"}; await cb.message.edit_text("📅 أرسل عدد الأسابيع:")
    elif d == "dur_months": states[uid] = "dur_input"; tmp[uid] = {'dur_unit': "month"}; await cb.message.edit_text("📅 أرسل عدد الشهور:")
    elif d == "delete":
        accs = db.all_acc()
        if accs:
            btns = [[KbBtn(f"🗑 {a['first_name'] or a['phone']}", callback_data=f"del_{a['id']}", style="danger")] for a in accs[:30]]
            btns.append([KbBtn("🔙 رجوع", callback_data="main", style="primary")])
            await cb.message.edit_text("اختر:", reply_markup=InlineKeyboardMarkup(btns))
        else: await cb.message.edit_text("❌", reply_markup=mu)
    elif d.startswith("del_"): db.del_acc(int(d.split("_")[1])); await cb.message.edit_text("✅", reply_markup=menu(uid))

async def msg_handler(c, m):
    uid = m.from_user.id
    if not db.is_admin(uid): return
    s = states.get(uid); t = m.text.strip() if m.text else ""

    if s == "admin_add_id":
        try:
            new_id = int(t); tmp[uid] = {"admin_id": new_id}; states[uid] = "admin_duration"
            await m.reply("⏰ **اختر المدة:**", reply_markup=duration_menu())
        except: await m.reply("❌"); states.pop(uid, None)
        return
    if s == "dur_input":
        try:
            val = int(t)
            if val <= 0: raise ValueError
            unit = tmp[uid]['dur_unit']
            if unit == "minute": expiry = (datetime.now() + timedelta(minutes=val)).isoformat(); label = f"{val} دقيقة"
            elif unit == "hour": expiry = (datetime.now() + timedelta(hours=val)).isoformat(); label = f"{val} ساعة"
            elif unit == "day": expiry = (datetime.now() + timedelta(days=val)).isoformat(); label = f"{val} يوم"
            elif unit == "week": expiry = (datetime.now() + timedelta(weeks=val)).isoformat(); label = f"{val} أسبوع"
            else: expiry = (datetime.now() + timedelta(days=val*30)).isoformat(); label = f"{val} شهر"
            db.add_admin(tmp[uid]['admin_id'], expiry, uid)
            name, username = await get_user_info(uid)
            await send_log(f"👑 **مشرف جديد**\n🆔 `{tmp[uid]['admin_id']}`\n⏰ {label}\n👤 بواسطة: {name} | {username}")
            await m.reply(f"✅ تم!\n🆔 {tmp[uid]['admin_id']}\n⏰ {label}", reply_markup=admin_manage_menu())
        except: await m.reply("❌ رقم غير صحيح")
        states.pop(uid, None); tmp.pop(uid, None); return
    if s == "import_sess":
        if not m.document:
            return await m.reply("📂 ابعت ملف `.session` أو `.zip` جواه جلسات (أو JSON بتصدير البوت).", reply_markup=import_done_menu())
        fname = (getattr(m.document, "file_name", "") or "").lower()
        wait = await m.reply("⏳ جاري الاستيراد...")
        if fname.endswith(".json"):
            fp = await m.download(file_name=f"{BACKUPS}/imp_{int(time.time())}.json")
            ok, result = import_sessions_json(fp)
            try: os.remove(fp)
            except: pass
            if ok and result:
                loaded = await am.load_all()
                await wait.edit_text(f"✅ **تم استيراد {result} حساب**\n🚀 شغال: {loaded}\n📊 إجمالي: {db.count()}\n\nتقدر تبعت ملف تاني أو اضغط ✅ تم.", reply_markup=import_done_menu())
            elif ok:
                await wait.edit_text("⚠️ الملف ده مشفيهوش جلسات (يمكن ده ملف إعدادات جانب الـ session).\nابعت ملف `.session` نفسه أو `.zip`.", reply_markup=import_done_menu())
            else:
                await wait.edit_text(f"❌ {result}", reply_markup=import_done_menu())
            return
        res = await am.import_session_files(m)
        ok_n = len(res["ok"]); dup = res["dup"]; fails = res["fail"]
        lines = [f"📂 **نتيجة الاستيراد**\n\n✅ اتضاف وشغال: {ok_n}"]
        if dup: lines.append(f"♻️ موجود مسبقاً: {dup}")
        if fails: lines.append(f"❌ فشل: {len(fails)}")
        if res["ok"]:
            lines.append("\n**الحسابات الجديدة:**")
            lines += [f"• {n}" for n in res["ok"][:25]]
        if fails:
            lines.append("\n**أخطاء:**")
            lines += [f"• {n} — {r}" for n, r in fails[:10]]
        lines.append(f"\n📊 إجمالي الحسابات دلوقتي: {db.count()}")
        if res["ok"]:
            lines.append("✅ الحسابات دي جاهزة للرشق على طول.")
        lines.append("تقدر تبعت ملف تاني، ولما تخلص اضغط ✅ تم.")
        text_out = "\n".join(lines)
        try: await wait.edit_text(text_out, reply_markup=import_done_menu())
        except: await m.reply(text_out, reply_markup=import_done_menu())
        name, username = await get_user_info(uid)
        await send_log(f"📂 **استيراد جلسات ملفات**\n👤 {name} | {username}\n✅ {ok_n} | ♻️ {dup} | ❌ {len(fails)}")
        return
    if s == "import_file":
        if m.document:
            msg = await m.reply("⏳..."); fp = await m.download(file_name=f"{BACKUPS}/imp_{int(time.time())}.json")
            ok, result = import_sessions_json(fp)
            if ok:
                await msg.edit_text(f"✅ {result}\n⏳ تحميل...", reply_markup=menu_acc())
                loaded = await am.load_all()
                name, username = await get_user_info(uid)
                await send_log(f"📥 **استيراد JSON**\n👤 {name} | {username}\n✅ {result} | 🚀 {loaded}")
                await msg.edit_text(f"✅ {result} | 🚀 {loaded}", reply_markup=menu_acc())
            else: await msg.edit_text(f"❌ {result}", reply_markup=menu_acc())
            states.pop(uid, None)
        return
    if not t: return
    if s == "password" and t.lower() in ["تخطي","skip"]:
        temp_data = tmp.get(uid)
        if temp_data and 'client' in temp_data: await temp_data['client'].stop()
        states.pop(uid, None); tmp.pop(uid, None); return await m.reply("⚠️ تم", reply_markup=menu_acc())
    if s == "phone":
        phone = t.replace(" ","")
        if not phone.startswith("+"): phone = "+" + phone
        msg = await m.reply("⏳..."); result = await am.send_code(phone)
        if result['ok']:
            tmp[uid] = {"client": result['client'], "phone": phone, "hash": result['hash']}
            states[uid] = "code"
            await msg.edit_text(code_screen_text(phone, result), reply_markup=code_menu())
        else: await msg.edit_text(result['err']); states.pop(uid, None)
    elif s == "code":
        temp_data = tmp.get(uid)
        if not temp_data: states.pop(uid, None); return await m.reply("❌")
        msg = await m.reply("⏳..."); result = await am.sign_in(temp_data['client'], temp_data['phone'], temp_data['hash'], t)
        if result['ok']:
            await msg.edit_text(f"✅ {result['name']}", reply_markup=menu_acc())
            name, username = await get_user_info(uid)
            await send_log(f"➕ **حساب جديد**\n👤 الاسم: {result['name']}\n📱 `{temp_data['phone']}`\nبواسطة: {name} | {username}")
            states.pop(uid, None); tmp.pop(uid, None)
        elif result.get('need_pass'): states[uid] = "password"; await msg.edit_text("🔐 كلمة المرور:")
        else:
            states[uid] = "code"
            await msg.edit_text(result['err'], reply_markup=code_menu())
    elif s == "password":
        temp_data = tmp.get(uid)
        if not temp_data: states.pop(uid, None); return await m.reply("❌")
        msg = await m.reply("⏳..."); result = await am.check_pass(temp_data['client'], t)
        if result['ok']: await msg.edit_text("✅", reply_markup=menu_acc())
        else: await msg.edit_text(f"❌ {result['err']}")
        states.pop(uid, None); tmp.pop(uid, None)
    elif s == "channels":
        chs = [l.strip() for l in t.split("\n") if l.strip().startswith("@") or "t.me/" in l.strip()]
        if not chs: return await m.reply("❌")
        name, username = await get_user_info(uid)
        await send_log(f"📢 **بدأ رشق قنوات**\n👤 {name} | {username}\n📊 {len(chs)} قناة")
        msg = await m.reply(f"📢 جاري...", reply_markup=cancel_button())
        ok, fail, elapsed = await am.turbo_join(uid, chs, msg)
        await send_log(f"📢 **انتهى**\n✅ {ok} | ❌ {fail}\n⏱ {int(elapsed)}ث")
        await msg.edit_text(f"📢 **تم!**\n✅ {ok} | ❌ {fail}", reply_markup=menu_tools()); states.pop(uid, None)
    elif s == "rush_seconds":
        try:
            secs = int(t)
            if secs < 1 or secs > 60: raise ValueError
            tmp[uid]['rush_seconds'] = secs
            nxt = tmp[uid].get('next_after_mode')
            states.pop(uid, None)
            if nxt == "comment_multi":
                states[uid] = "comment_multi_words"
                await m.reply(f"🕐 {secs} ثانية\n📝 أرسل الكلمات (كل كلمة بسطر):")
            elif nxt == "comment_single":
                states[uid] = "comment_single_word"
                await m.reply(f"🕐 {secs} ثانية\n📝 أرسل الكلمة:")
            elif nxt == "roulette":
                await run_roulette(uid, m, secs)
            elif nxt == "react":
                states[uid] = "react_emoji"
                await m.reply(f"🕐 {secs} ثانية\n🎭 أرسل الرموز أو `عشوائي`:")
            elif nxt == "vote":
                await run_vote(uid, m, secs)
            elif nxt == "vote_images":
                await run_vote_images(uid, m, secs)
            elif nxt == "vote_images_manual":
                await run_vote_images_manual(uid, m, secs)
            elif nxt == "vote_strong":
                await run_vote_strong(uid, m, secs)
            elif nxt == "ref":
                await run_ref(uid, m, secs)
        except:
            await m.reply("❌ أرسل رقم بين 1 و 60")

    # ═══ نشر قصص ═══
    elif s == "story_channel":
        if "t.me/" not in t and not t.startswith("@"):
            return await m.reply("❌ رابط غير صحيح")
        tmp[uid]['story_channel'] = t
        states[uid] = "story_count"
        await m.reply(f"📸 الحسابات: {db.count()}\nكم حساب ينشر القصة؟")
    elif s == "story_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        channel = tmp[uid]['story_channel']
        accs = db.all_acc()[:cnt]
        name, username = await get_user_info(uid)
        await send_log(
            f"📸 **بدأ نشر القصص**\n"
            f"👤 {name} | {username}\n"
            f"📊 {cnt} حساب\n"
            f"📍 `{channel}`"
        )
        msg = await m.reply("📸 جاري...", reply_markup=cancel_button())
        ok, fail, elapsed, cancelled = await mass_post_stories(am, uid, accs, channel, msg)
        await send_log(f"📸 **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}")
        await msg.edit_text(f"📸 **تم!**\n✅ {ok} قصة | ❌ {fail}", reply_markup=menu_tools())
        states.pop(uid, None); tmp.pop(uid, None)

    # ═══ تصويت بصور ═══
    elif s == "vote_images_channel":
        if t.startswith("@"): tmp[uid]['vote_channel'] = t
        elif "t.me/" in t:
            tmp[uid]['vote_channel'] = t
        else: tmp[uid]['vote_channel'] = "@" + t
        states[uid] = "vote_images_link"
        await m.reply("🖼 أرسل رابط التصويت:")
    elif s == "vote_images_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['vote_link'] = t
        states[uid] = "vote_images_count"
        await m.reply(f"🖼 كم حساب؟")
    elif s == "vote_images_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['vote_count'] = cnt
        tmp[uid]['next_after_mode'] = "vote_images"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())

    # ═══ تصويت بصور — كابتشا يدوي ═══
    elif s == "vote_images_manual_channel":
        if t.startswith("@"): tmp[uid]['vote_channel'] = t
        elif "t.me/" in t:
            tmp[uid]['vote_channel'] = t
        else: tmp[uid]['vote_channel'] = "@" + t
        states[uid] = "vote_images_manual_link"
        await m.reply("🚀 أرسل رابط التصويت:")
    elif s == "vote_images_manual_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['vote_link'] = t
        states[uid] = "vote_images_manual_count"
        await m.reply(f"🚀 كم حساب؟")
    elif s == "vote_images_manual_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['vote_count'] = cnt
        tmp[uid]['next_after_mode'] = "vote_images_manual"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())

    # ═══ التعليقات ═══
    elif s == "comment_multi_link":
        if "t.me/" not in t: return await m.reply("❌")
        chat_id, msg_id = parse_message_link(t)
        if not chat_id: return await m.reply("❌")
        tmp[uid]['comment_chat_id'] = chat_id
        tmp[uid]['comment_msg_id'] = msg_id
        states[uid] = "comment_multi_count"
        await m.reply(f"💬 الحسابات: {db.count()}\nكم حساب؟")
    elif s == "comment_multi_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['comment_count'] = cnt
        tmp[uid]['next_after_mode'] = "comment_multi"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())
    elif s == "comment_multi_words":
        words = [w.strip() for w in t.split("\n") if w.strip()]
        if not words: return await m.reply("❌")
        chat_id = tmp[uid]['comment_chat_id']
        msg_id = tmp[uid]['comment_msg_id']
        cnt = tmp[uid]['comment_count']
        mode = tmp[uid].get('rush_mode', 'seconds')
        secs = tmp[uid].get('rush_seconds', 5)
        accs = db.all_acc()[:cnt]
        link = build_link(chat_id, msg_id)
        name, username = await get_user_info(uid)
        mode_label = "⚡ فائق" if mode == "turbo" else f"🕐 {secs}ث"
        await send_log(
            f"💬 **بدأ رشق تعليقات متعددة**\n"
            f"👤 {name} | {username}\n"
            f"📊 {cnt}\n🔗 {link}\n"
            f"📝 {', '.join(words[:5])}\n⚙️ {mode_label}"
        )
        msg = await m.reply(f"💬 جاري...", reply_markup=cancel_button())
        ok, fail, elapsed, cancelled = await am.mass_comment_multi(uid, accs, chat_id, msg_id, words, mode, secs, msg)
        await send_log(f"💬 **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}\n⏱ {int(elapsed)}ث")
        await msg.edit_text(f"💬 **تم!**\n✅ {ok} | ❌ {fail}\n⏱ {int(elapsed)}ث", reply_markup=menu_roulette())
        states.pop(uid, None); tmp.pop(uid, None)
    elif s == "comment_single_link":
        if "t.me/" not in t: return await m.reply("❌")
        chat_id, msg_id = parse_message_link(t)
        if not chat_id: return await m.reply("❌")
        tmp[uid]['comment_chat_id'] = chat_id
        tmp[uid]['comment_msg_id'] = msg_id
        states[uid] = "comment_single_count"
        await m.reply(f"💬 الحسابات: {db.count()}\nكم حساب؟")
    elif s == "comment_single_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['comment_count'] = cnt
        tmp[uid]['next_after_mode'] = "comment_single"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())
    elif s == "comment_single_word":
        word = t.strip()
        if not word: return await m.reply("❌")
        chat_id = tmp[uid]['comment_chat_id']
        msg_id = tmp[uid]['comment_msg_id']
        cnt = tmp[uid]['comment_count']
        mode = tmp[uid].get('rush_mode', 'seconds')
        secs = tmp[uid].get('rush_seconds', 5)
        accs = db.all_acc()[:cnt]
        link = build_link(chat_id, msg_id)
        name, username = await get_user_info(uid)
        mode_label = "⚡ فائق" if mode == "turbo" else f"🕐 {secs}ث"
        await send_log(
            f"💬 **بدأ رشق تعليق واحد**\n"
            f"👤 {name} | {username}\n"
            f"📊 {cnt}\n🔗 {link}\n"
            f"📝 `{word}`\n⚙️ {mode_label}"
        )
        msg = await m.reply(f"💬 جاري...", reply_markup=cancel_button())
        ok, fail, elapsed, cancelled = await am.mass_comment_single(uid, accs, chat_id, msg_id, word, mode, secs, msg)
        await send_log(f"💬 **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}\n⏱ {int(elapsed)}ث")
        await msg.edit_text(f"💬 **تم!**\n✅ {ok} | ❌ {fail}\n⏱ {int(elapsed)}ث", reply_markup=menu_roulette())
        states.pop(uid, None); tmp.pop(uid, None)

    # ═══ تفاعلات ═══
    elif s == "react_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['react_link'] = t; states[uid] = "react_count"; await m.reply(f"🎭 كم حساب؟")
    elif s == "react_count":
        total = db.count(); cnt = total if t in ["الكل", "all"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['react_count'] = cnt
        tmp[uid]['next_after_mode'] = "react"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())
    elif s == "react_emoji":
        if t == "عشوائي" or t.lower() == "random": custom_emojis = None; random_emoji = True
        else:
            custom_emojis = [e.strip() for e in t.split() if e.strip()]; random_emoji = False
            if not custom_emojis: return await m.reply("❌")
        link = tmp[uid]['react_link']; cnt = tmp[uid]['react_count']; accs = db.all_acc()[:cnt]
        mode = tmp[uid].get('rush_mode', 'seconds')
        secs = tmp[uid].get('rush_seconds', 5)
        name, username = await get_user_info(uid)
        mode_label = "⚡ فائق" if mode == "turbo" else f"🕐 {secs}ث"
        await send_log(f"🎭 **بدأ تفاعل**\n👤 {name}\n📊 {cnt}\n🔗 {link}\n⚙️ {mode_label}")
        msg = await m.reply(f"🎭 جاري...", reply_markup=cancel_button())
        ok, fail, elapsed, _ = await am.mass_reactions(uid, accs, link, random_emoji=random_emoji, emoji_list=custom_emojis if not random_emoji else None, msg=msg, mode=mode, interval_seconds=secs)
        await send_log(f"🎭 **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}")
        await msg.edit_text(f"🎭 **تم!**\n✅ {ok} | ❌ {fail}", reply_markup=menu_react()); states.pop(uid, None); tmp.pop(uid, None)

    # ═══ إحالات ═══
    elif s == "ref_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['ref_link'] = t; states[uid] = "ref_channels"; await m.reply("📺 أرسل القنوات أو `تم`:")
    elif s == "ref_channels":
        if t in ["تم", "لا"]: tmp[uid]['ref_channels'] = []
        else: tmp[uid]['ref_channels'] = [l.strip() for l in t.split("\n") if l.strip()]
        states[uid] = "ref_count"; await m.reply(f"📊 كم حساب؟")
    elif s == "ref_count":
        total = db.count(); cnt = total if t in ["الكل", "all"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['ref_count'] = cnt
        tmp[uid]['next_after_mode'] = "ref"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())

    # ═══ تصويت عادي/فائق/بمدة ═══
    elif s == "vote_channel":
        tmp[uid]['vote_channel'] = t; states[uid] = "vote_link"; await m.reply("🗳 أرسل رابط التصويت:")
    elif s == "vote_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['vote_link'] = t
        mode = tmp[uid].get('mode', 'normal')
        if mode == 'fast': states[uid] = "vote_count"; await m.reply(f"🗳⚡ كم تصويت؟")
        elif mode == 'scheduled': states[uid] = "vote_scheduled_count"; await m.reply(f"🗳⏰ كم تصويت/دفعة؟")
        elif mode == 'strong': states[uid] = "vote_strong_count"; await m.reply("🔥 كم حساب؟")
        else: states[uid] = "vote_count"; await m.reply(f"🗳 كم حساب؟")
    elif s == "vote_count":
        total = db.count(); cnt = total if t in ["الكل", "all"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['vote_count'] = cnt
        tmp[uid]['next_after_mode'] = "vote"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())
    elif s == "vote_strong_count":
        total = db.count(); cnt = total if t in ["الكل", "all"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['vote_count'] = cnt
        tmp[uid]['next_after_mode'] = "vote_strong"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())
    elif s == "vote_scheduled_count":
        vpi = int(t) if t.isdigit() and int(t) > 0 else 5
        tmp[uid]['votes_per_interval'] = vpi; states[uid] = "vote_scheduled_interval"
        await m.reply("⏰ كم ثانية بين الدفعات؟")
    elif s == "vote_scheduled_interval":
        interval = int(t) if t.isdigit() and int(t) >= 10 else 60
        channel = tmp[uid]['vote_channel']; link = tmp[uid]['vote_link']; vpi = tmp[uid]['votes_per_interval']
        accs = db.all_acc()
        name, username = await get_user_info(uid)
        await send_log(f"🗳⏰ **تصويت بمدة**\n👤 {name}\n📊 {vpi} كل {interval}ث\n📍 {channel}")
        msg = await m.reply(f"🗳⏰ جاري...", reply_markup=cancel_button())
        ok, fail, elapsed, cancelled = await am.mass_vote_captcha_turbo(uid, accs, channel, link, len(accs), msg, mode="seconds", seconds=interval)
        await send_log(f"🗳⏰ **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}")
        await msg.edit_text(f"🗳⏰ **تم!**\n✅ {ok}\n❌ {fail}", reply_markup=menu_vote()); states.pop(uid, None); tmp.pop(uid, None)

    # ═══ روليت ═══
    elif s == "roulette_link":
        if "t.me/" not in t: return await m.reply("❌")
        tmp[uid]['roulette_link'] = t
        states[uid] = "roulette_count"
        await m.reply(f"🎰 الحسابات: {db.count()}\nكم؟")
    elif s == "roulette_count":
        total = db.count()
        cnt = total if t in ["الكل", "all", "كل"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['roulette_count'] = cnt
        tmp[uid]['next_after_mode'] = "roulette"
        states[uid] = "await_mode"
        await m.reply("⚡ **اختر نوع الرشق:**", reply_markup=mode_menu())


# ═══════════════════════════════════════════════════════════════
# 🛡 محرك الكابتشا القوية (V13) — منسوخ من نسخة rakfast
# ═══════════════════════════════════════════════════════════════
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

def v3_nd(s):
    return (s or "").translate(AR_DIGITS)

# ═══════════════════════════════════════════════════════════════
# 1) محرك الكابتشا القوية (يطبّق على التصويتات وكل شيء)
# ═══════════════════════════════════════════════════════════════
V3_OK_WORDS = ("✅", "تم التحقق", "تم الاشتراك", "تم الانضمام", "تم التصويت", "تم التصويت بنجاح",
               "بنجاح", "أهلاً", "اهلا وسهلا", "مرحبا", "نجاح", "شكراً", "شكرا", "تم بنجاح",
               "تم", "success", "verified", "confirmed")
V3_BAD_WORDS = ("❌", "خطأ", "خطا", "غلط", "حاول مرة", "حاول مره", "انتهت المحاولات", "غير صحيح",
                "wrong", "incorrect", "try again", "إجابة خاطئة", "اجابة خاطئة", "فشل")

V3_READY_KW = ["لست روبوت", "لست روبوتاً", "ما انا روبوت", "تأكيد", "تحقق", "التحقق", "متابعة",
               "اضغط للتحقق", "verify", "confirm", "continue", "i'm not a robot", "ابدأ",
               "اضغط هنا", "اضغط علي", "جاهز", "تحقق من", "اشتراك", "انضمام"]

V3_EMOJI_WORDS = {
    "قلب": "❤️", "حب": "❤️", "نجمة": "⭐", "نجمه": "⭐", "شمس": "☀️", "قمر": "🌙",
    "ورد": "🌹", "وردة": "🌹", "زهرة": "🌸", "تفاح": "🍎", "موز": "🍌", "عنب": "🍇",
    "سيارة": "🚗", "طائرة": "✈️", "بيت": "🏠", "كلب": "🐶", "قطة": "🐱", "سمك": "🐟",
    "شجرة": "🌳", "ماء": "💧", "نار": "🔥", "كرة": "⚽", "قلم": "✏️", "كتاب": "📚",
    "هاتف": "📱", "ساعة": "⏰", "موسيقى": "🎵", "تاج": "👑", "سهم": "⬆️", "دائرة": "⭕",
    "مربع": "🟦", "مثلث": "🔺", "صح": "✅", "خطأ": "❌", "خطا": "❌", "قفل": "🔒",
    "مفتاح": "🔑", "باب": "🚪", "عين": "👁", "يد": "✋", "صورة": "🖼", "أرض": "🌍",
    "ارض": "🌍", "قوس": "🌈", "قوس قزح": "🌈", "ثلج": "❄️", "برد": "❄️", "برق": "⚡",
}

def v3_pick_btn(msg, cbs, tried):
    """يختار أفضل زر مرشح حسب نص الكابتشا. يرجع index أو None"""
    text = (msg.text or msg.caption or "") or ""
    low = text.lower()
    norm = v3_nd(text)

    def _bt(i):
        return v3_nd((cbs[i].text or "").strip())

    # 1) رياضيات (مع أرقام عربية) — مطابقة الرقم بالظبط أولاً ثم ضمن النص
    res = solve_math_captcha(norm)
    if res is None:
        res = solve_math_captcha(text)
    if res is not None:
        rs = str(res)
        for i in range(len(cbs)):
            if i in tried: continue
            if _bt(i).strip() == rs:
                return i
        for i in range(len(cbs)):
            if i in tried: continue
            if re.search(r"(?<!\d)" + re.escape(rs) + r"(?!\d)", _bt(i)):
                return i

    # 2) كلمة بين علامات تنصيص
    for mm in re.findall(r"[«\"'“”]([^«»\"'“”]{1,30})[»\"'“”]", text):
        w = mm.strip()
        if not w: continue
        for i, b in enumerate(cbs):
            if i in tried: continue
            bt = (b.text or "").strip()
            if w == bt or w in bt:
                return i

    # 3) إيموجي الهدف بالحرف
    tgt = extract_target_emoji(text) or extract_emoji_from_captcha(text)
    if tgt:
        want = normalize_emoji(tgt)
        for i, b in enumerate(cbs):
            if i in tried: continue
            bt = normalize_emoji(b.text or "")
            if want and (want == bt or want in bt):
                return i

    # 4) كلمة إيموجي (قلب/نجمة/...)
    for w, em in V3_EMOJI_WORDS.items():
        if w in text:
            e = normalize_emoji(em)
            for i, b in enumerate(cbs):
                if i in tried: continue
                bt = normalize_emoji(b.text or "")
                if e and e in bt:
                    return i
            for i, b in enumerate(cbs):
                if i in tried: continue
                if any(normalize_emoji(x) == e for x in extract_all_emojis(b.text or "")):
                    return i

    # 5) كود أرقام 4-6 خانات
    for mm in re.finditer(r"\d{4,6}", norm):
        code = mm.group(0)
        for i in range(len(cbs)):
            if i in tried: continue
            if code in _bt(i):
                return i

    # 6) نص الزر موجود داخل الرسالة
    for i, b in enumerate(cbs):
        if i in tried: continue
        bt = (b.text or "").strip()
        if len(bt) >= 2 and bt in text:
            return i

    # 7) أزرار تحقق/تأكيد جاهزة (بعد ما فشل كل شي — حتى ما نضغط زر جاهز بدل حل الكابتشا)
    for i, b in enumerate(cbs):
        if i in tried: continue
        bt = (b.text or "").strip(); btl = bt.lower()
        if any(k in bt or k in btl for k in V3_READY_KW):
            return i

    # 8) زر واحد بس والرسالة تقول اضغط
    if len(cbs) == 1 and 0 not in tried and any(k in low for k in ["اضغط", "تحقق", "كابتشا", "captcha", "verify", "اختر", "اختيار"]):
        return 0
    return None

def v3_is_cap_text(t):
    """هل نص الرسالة كابتشا (بأي نوع)؟"""
    t = t or ""
    try:
        if is_emoji_captcha_text(t):
            return True
    except Exception:
        pass
    try:
        if solve_math_captcha(v3_nd(t)) is not None:
            return True
    except Exception:
        pass
    low = t.lower()
    for k in ("كابتشا", "captcha", "تحقق", "اختر", "اضغط", "إيموجي", "ايموجي", "الأيموجي", "الإيموجي", "الإيموجيات", "الايموجي", "المطلوب", "رمز التحقق"):
        if k in t or k in low:
            return True
    return False

_V3_BAD_EXTRA = ("غير صحيح", "خطا", "خطأ", "غلط", "حاول مرة", "حاول مره", "مرة ثانية", "مره ثانية",
                 "انتهت المحاولات", "انتهت المحاوله", "wrong", "incorrect", "try again", "invalid")

# ───────── كابتشا «أرسل رقم التحقق» (اضغط الزر → يطلع رقم → اكتبه) ─────────
_AR_DIGITS_TBL = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

def _ar_digits(s):
    try:
        return str(s or "").translate(_AR_DIGITS_TBL)
    except Exception:
        return str(s or "")

TEXT_CODE_HINT = ("ارسال رقم", "إرسال رقم", "ارسل رقم", "أرسل رقم", "ارسل الرقم", "أرسل الرقم",
                  "ارسل هذا", "أرسل هذا", "ارسل الكود", "أرسل الكود", "ارسل كود", "أرسل كود",
                  "رقم التحقق", "رمز التحقق", "كود التحقق", "التحقق التالي", "التحقق التالي",
                  "رمز التاكيد", "رقم التاكيد", "للتأكيد", "لتأكيد",
                  "send this", "send the code", "send code", "send number", "send the number",
                  "enter this code", "verification code", "verify code", "enter code")

def v3_extract_text_code(t):
    """يستخرج رقم/كود التحقق المطلوب إرساله كنص (4-6 أرقام) من رسالة البوت، أو None"""
    if not t:
        return None
    tt = _ar_digits(_plain(t))
    low = tt.lower()
    if not any(k in tt or k in low for k in TEXT_CODE_HINT):
        return None
    # رسالة نجاح ما تطلب إرسال كود
    if any(w in tt for w in ("تم التحقق", "تم التفعيل", "بنجاح", "تم الاشتراك")) and \
       not any(w in tt for w in ("ارسل", "أرسل", "ارسال", "إرسال", "ادخل", "أدخل", "اكتب")):
        return None
    for m in re.finditer(r"(?<!\d)(\d{4,6})(?!\d)", tt):
        return m.group(1)
    return None

async def v3_textcode_finish(client, bot_username, prompt_msg, code, name=""):
    """البوت طلب «يرجى ارسال رقم التحقق 990414» → نرسل الرقم كنص وننتظر الجواب.
    يرجع (status, msg): ok / wrong / next / unknown"""
    try:
        for _rnd in range(3):
            sent = None
            try:
                sent = await client.send_message(bot_username, str(code))
            except FloodWait as _fw:
                await asyncio.sleep(min(getattr(_fw, "value", 2), _sp(5)))
                try:
                    sent = await client.send_message(bot_username, str(code))
                except Exception:
                    return "unknown", None
            except Exception:
                return "unknown", None
            base_id = max(int(getattr(sent, "id", 0) or 0), int(getattr(prompt_msg, "id", 0) or 0))
            deadline = time.time() + max(4.0, CAP_WAIT_AFTER_CLICK)
            step = 0.2
            _next_code = None
            while time.time() < deadline and not _next_code:
                await asyncio.sleep(step)
                step = min(step * 1.3, CAP_POLL_MAX)
                try:
                    got = await _recent_msgs(client, bot_username, 8)
                    msgs = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
                except Exception:
                    msgs = []
                for m in msgs:
                    if not m: continue
                    if int(getattr(m, "id", 0) or 0) <= base_id: continue
                    t = _plain(m.text or m.caption or "")
                    if not t: continue
                    tl = t.lower()
                    if any(w in t for w in V3_BAD_WORDS) or any(w in t or w in tl for w in _V3_BAD_EXTRA):
                        return "wrong_code", m
                    nc = v3_extract_text_code(t)
                    if nc and nc != str(code):
                        _next_code = nc; prompt_msg = m; break   # طلب كود ثاني
                    st = v3_eval_msg(m)
                    if st == "ok":
                        return "ok", m
                    if st == "next" and getattr(m, "reply_markup", None):
                        return "next", m
            if _next_code:
                code = _next_code
                continue
            return "unknown", None
        return "unknown", None
    except Exception:
        return "unknown", None

def v3_eval_msg(m):
    """يقيّم رسالة البوت بعد الضغط: wrong / next / ok / None"""
    t = _plain(getattr(m, "text", "") or getattr(m, "caption", "") or "")
    if not t:
        return None
    has_mk = bool(getattr(m, "reply_markup", None))
    tl = t.lower()
    if any(w in t for w in V3_BAD_WORDS) or any(w in t or w in tl for w in _V3_BAD_EXTRA):
        return "wrong"
    if has_mk and v3_is_cap_text(t):
        return "next"
    if any(w in t for w in V3_OK_WORDS) and not any(w in t for w in ("لم يتم", "ما تم", "لم ينته")):
        return "ok"
    if not has_mk and v3_is_cap_text(t):
        # رسالة كابتشا بلا أزرار (نادر) — نعتبرها نجاح إذا ما فيها كلمة خطأ
        return None
    return None

async def v3_after_click(client, bot_username, cur):
    """بعد الضغط: ok / wrong / next / unknown — ينتظر رد البوت فعلياً"""
    try:
        cur_id = int(getattr(cur, "id", 0) or 0)
        cur_txt = _plain(cur.text or cur.caption)
        old_mk = bool(getattr(cur, "reply_markup", None))
        deadline = time.time() + CAP_WAIT_AFTER_CLICK
        step = 0.25
        miss = 0
        _code_done = set()   # رسائل «ارسل رقم التحقق» اللي تمت معالجتها
        while True:
            await asyncio.sleep(step)
            step = min(step * 1.25, CAP_POLL_MAX)
            msgs = []
            try:
                got = await _recent_msgs(client, bot_username, 6)
                msgs = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
            except Exception:
                msgs = []
            # 1) رسالة جديدة بعد رسالة الكابتشا
            for m in msgs:
                if not m: continue
                _mid = int(getattr(m, "id", 0) or 0)
                if _mid > cur_id:
                    # 1-أ) البوت طلب «أرسل رقم التحقق 990414» → نكتبه ونبعثه
                    _cd = v3_extract_text_code(m.text or m.caption or "")
                    if _cd and _mid not in _code_done:
                        _code_done.add(_mid)
                        st_c, nm_c = await v3_textcode_finish(client, bot_username, m, _cd)
                        if st_c in ("ok", "wrong_code", "next"):
                            return st_c, nm_c
                        continue
                    st = v3_eval_msg(m)
                    if st:
                        return st, m
            # 2) الرسالة نفسها — انعدلت؟
            fresh = None
            for m in msgs:
                if m and int(getattr(m, "id", 0) or 0) == cur_id:
                    fresh = m; break
            if fresh is None:
                try:
                    fresh = await client.get_messages(bot_username, cur_id)
                except Exception:
                    fresh = None
            if fresh is None:
                miss += 1
                if miss >= 2:
                    return "ok", None   # البوت حذف رسالة الكابتشا = نجحنا
            else:
                miss = 0
                nt = _plain(fresh.text or fresh.caption)
                if nt and nt != cur_txt:
                    _cd2 = v3_extract_text_code(fresh.text or fresh.caption or "")
                    if _cd2 and cur_id not in _code_done:
                        _code_done.add(cur_id)
                        st_c2, nm_c2 = await v3_textcode_finish(client, bot_username, fresh, _cd2)
                        if st_c2 in ("ok", "wrong_code", "next"):
                            return st_c2, nm_c2
                    st = v3_eval_msg(fresh)
                    if st:
                        return st, fresh
                    if not getattr(fresh, "reply_markup", None):
                        return "ok", fresh
                else:
                    if old_mk and not getattr(fresh, "reply_markup", None):
                        return "ok", fresh
            if time.time() >= deadline:
                return "unknown", None
    except Exception:
        return "unknown", None

async def v3_solve_strong(client, bot_username, name="", since=None, msg=None, max_rounds=10):
    """حل كابتشا قوي متعدد الخطوات: رياضيات/إيموجي مميز/كلمة/أرقام/أزرار تحقق + تعلّم من الخطأ.
    يرجع (نجح؟, وصف)"""
    try:
        cur = msg
        if cur is None:
            deadline = time.time() + max(3.0, MSG_TIMEOUT)
            step = 0.25
            while time.time() < deadline:
                try:
                    got = await _recent_msgs(client, bot_username, 8)
                    msgs = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
                except Exception:
                    msgs = []
                for m in msgs:
                    if not m: continue
                    if since and m.date and m.date.timestamp() < since - 3: continue
                    if getattr(m, "reply_markup", None) and (m.text or m.caption):
                        cur = m; break
                if cur: break
                await asyncio.sleep(step)
                step = min(step * 1.6, 0.6)
            if cur is None:
                return True, f"✅ {name} - بدون كابتشا"

        tried = set()
        unknowns = 0
        _wrong_code = 0
        for rnd in range(max_rounds):
            text = (cur.text or cur.caption or "").strip()
            markup = getattr(cur, "reply_markup", None)
            if not markup:
                return True, f"✅ {name} - بدون أزرار"
            try:
                all_btns = [b for row in markup.inline_keyboard for b in row]
            except Exception:
                return True, f"✅ {name} - بدون أزرار"
            cbs = [b for b in all_btns if getattr(b, "callback_data", None)]
            if not cbs:
                return True, f"✅ {name} - بدون كابتشا"

            # إيموجي مميز (doc id) — المحرك المتعلّم
            tgt = cap_target(cur)
            if tgt.get("doc") or (tgt.get("alt") and is_emoji_captcha_text(text)):
                try:
                    ok_e, lbl_e = await am._premium_solve(client, bot_username, cur, name)
                    if ok_e:
                        return True, lbl_e
                except Exception:
                    pass

            idx = v3_pick_btn(cur, cbs, tried)
            if idx is None:
                cand = [i for i in range(len(cbs)) if i not in tried]
                if not cand:
                    return False, f"❌ {name} - كابتشا ما انحلّت"
                idx = cand[0]
            btn = cbs[idx]
            tried.add(idx)
            ok_click = await am.click_button_obj(client, cur, bot_username, btn)
            if not ok_click:
                unknowns += 1
                if unknowns >= 2:
                    return False, f"❌ {name} - ما قدرت أضغط الزر"
                continue
            st, nm = await v3_after_click(client, bot_username, cur)
            if st == "ok":
                return True, f"✅ {name} - تحقق ({(btn.text or '').strip()[:18]})"
            if st == "next" and nm is not None:
                cur = nm; tried.clear(); unknowns = 0; continue
            if st == "wrong_code":
                # الرقم اللي بعثناه غلط → نعيد نفس الزر (يجيب كود جديد) لجولتين
                _wrong_code += 1
                if _wrong_code <= 2:
                    await asyncio.sleep(_sp(0.4))
                    tried.discard(idx)
                    continue
                return False, f"❌ {name} - رقم التحقق غلط"
            if st == "wrong":
                unknowns = 0
                if nm is not None and getattr(nm, "reply_markup", None) and getattr(nm, "id", None) != getattr(cur, "id", None):
                    cur = nm; tried.clear()
                continue
            # unknown — البوت ما رد
            # V13: مهلة قصيرة إضافية قبل ما نضغط زر ثاني (منع ضغط/تصويت مزدوج)
            await asyncio.sleep(_sp(0.8))
            st2, nm2 = await v3_after_click(client, bot_username, cur)
            if st2 == "ok":
                return True, f"✅ {name} - تحقق"
            if st2 == "next" and nm2 is not None:
                cur = nm2; tried.clear(); unknowns = 0; continue
            if st2 == "wrong_code":
                _wrong_code += 1
                if _wrong_code <= 2:
                    await asyncio.sleep(_sp(0.4))
                    tried.discard(idx)
                    continue
                return False, f"❌ {name} - رقم التحقق غلط"
            if st2 == "wrong":
                unknowns = 0
                if nm2 is not None and getattr(nm2, "reply_markup", None) and getattr(nm2, "id", None) != getattr(cur, "id", None):
                    cur = nm2; tried.clear()
                continue
            unknowns += 1
            if unknowns >= 2:
                return False, f"❌ {name} - البوت ما رد على الكابتشا"
        return False, f"❌ {name} - كابتشا ما انحلّت"
    except Exception as e:
        return False, f"❌ {name} - {type(e).__name__}"

# ═══════════════════════════════════════════════════════════════
# 2) تصويت قوي (يستخدم محرك الكابتشا القوية)
# ═══════════════════════════════════════════════════════════════
async def v3_vote_one(client, channel, vote_link, name=""):
    try:
        if channel:
            await am.join_ch(client, channel)
        link = (vote_link or "").replace("https://t.me/", "").replace("http://t.me/", "").strip()
        if "?" not in link:
            return False, f"❌ {name} - رابط غير صالح"
        bot_username, param = link.split("?", 1)
        bot_username = bot_username.strip()
        start_param = param.replace("start=", "").strip()
        send_time = time.time()
        await client.send_message(bot_username, f"/start {start_param}")
        first = await wait_reply(client, bot_username, send_time)
        joined = await am.auto_join_from_bot(client, bot_username, name)
        if joined:
            # V13: بعد الانضمام نضغط زر التحقق فقط — ممنوع إعادة /start (كان يسبب تصويت مزدوج)
            await am.v13_verify_click(client, bot_username)
            await asyncio.sleep(_sp(0.5))
        if first is None and joined:
            t2 = time.time()
            try:
                await client.send_message(bot_username, f"/start {start_param}")
            except Exception:
                pass
            await wait_reply(client, bot_username, t2)
        target = None
        deadline = time.time() + 6
        while time.time() < deadline and target is None:
            try:
                got = await _recent_msgs(client, bot_username, 8)
                msgs = list(got) if isinstance(got, (list, tuple)) else ([got] if got else [])
            except Exception:
                msgs = []
            for m in msgs:
                if not m or not (m.text or m.caption): continue
                if getattr(m, "reply_markup", None):
                    target = m; break
            if target is None:
                await asyncio.sleep(_sp(0.2))
        if target is None:
            if first is not None:
                return True, f"✅ {name} - بدون كابتشا"
            return False, f"❌ {name} - البوت ما رد"
        return await v3_solve_strong(client, bot_username, name, msg=target)
    except Exception as e:
        return False, f"❌ {name} - {type(e).__name__}"

# ═══════════════════════════════════════════════════════════════
# 3) القناة المخصوصة + المشاهدات + التفاعلات

# ═══════════════════════════════════════════════════════════════


async def mass_vote_strong(uid, accs, channel, vote_link, required_votes, msg=None, mode="seconds", seconds=5):
    """🔥 رشق تصويتات تناهيد — كل حساب يحل الكابتشا القوية (حتى 10 جولات)"""
    successful = 0; failed = 0
    cancel_flags[uid] = False; start = time.time()

    async def process_vote(acc):
        try:
            client = await am.get_client(acc['user_id'])
        except Exception:
            client = None
        if not client:
            return False
        name = acc['first_name'] or str(acc['user_id'])
        try:
            ok, lbl = await v3_vote_one(client, channel, vote_link, name)
            if ok:
                return True
            print(f"🔥 {lbl}", flush=True)
            return False
        except Exception as e:
            print(f"🔥 vote err {name}: {type(e).__name__}", flush=True)
            return False

    if mode == "turbo":
        idx = 0
        while idx < len(accs) and successful < required_votes:
            if cancel_flags.get(uid, False): break
            batch = accs[idx:idx+16]
            batch_start = time.time()
            results = await asyncio.gather(*[process_vote(a) for a in batch])
            for s0 in results:
                if s0:
                    successful += 1
                    if successful >= required_votes: break
                else:
                    failed += 1
            idx += 16
            if msg:
                try: await msg.edit_text(f"🔥 {successful}/{required_votes}\n❌ {failed}\n✅ {min(idx, len(accs))}/{len(accs)}", reply_markup=cancel_button())
                except: pass
            elapsed = time.time() - batch_start
            if elapsed < TURBO_PAUSE and idx < len(accs):
                await asyncio.sleep(TURBO_PAUSE - elapsed)
    else:
        for i, acc in enumerate(accs):
            if cancel_flags.get(uid, False): break
            if successful >= required_votes: break
            s0 = await process_vote(acc)
            if s0: successful += 1
            else: failed += 1
            if msg:
                try: await msg.edit_text(f"🔥 {successful}/{required_votes}\n❌ {failed}", reply_markup=cancel_button())
                except: pass
            if i < len(accs) - 1:
                for _ in range(seconds):
                    if cancel_flags.get(uid, False): break
                    await asyncio.sleep(1)
    return successful, failed, time.time() - start, cancel_flags.get(uid, False)


async def v9_watchdog_loop():
    """V9: حارس الاتصالات — كل 45 ثانية ينضّف المقطوعة ويعيد فتح القليل منها بهدوء"""
    while True:
        await asyncio.sleep(45)
        try:
            dead_ids = []
            for uid, c in list(am.clients.items()):
                try:
                    conn = bool(getattr(c, "is_connected", False))
                except Exception:
                    conn = False
                if conn:
                    continue
                V9_CONN_STAT["drop"] += 1
                dead_ids.append((uid, am.last_used.get(uid, 0) or 0))
                am.clients.pop(uid, None); am.last_used.pop(uid, None)
            now = time.time()
            for uid, lu in dead_ids[:4]:
                if now - lu > 900:
                    continue
                if now < V9_DEAD_UNTIL.get(uid, 0):
                    continue
                try:
                    await asyncio.wait_for(am.get_client(uid), timeout=70)
                except Exception:
                    pass
        except Exception as e:
            print(f"⚠️ v9_watchdog: {e}", flush=True)


async def run_roulette(uid, m, secs):
    link = tmp[uid]['roulette_link']; cnt = tmp[uid]['roulette_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🎰 **بدأ روليت**\n👤 {name}\n📊 {cnt}\n🔗 {link}\n⚙️ {'⚡ فائق' if mode=='turbo' else f'🕐 {secs}ث'}")
    msg = await m.reply(f"🎰 جاري...", reply_markup=cancel_button())
    ok, fail, elapsed, cancelled = await am.mass_roulette_scheduled(uid, accs, link, mode, secs, msg)
    await send_log(f"🎰 **انتهى**\n👤 {name}\n🔗 {link}\n✅ {ok} | ❌ {fail}")
    await msg.edit_text(f"🎰 **تم!**\n✅ {ok} | ❌ {fail}", reply_markup=menu_roulette())
    states.pop(uid, None); tmp.pop(uid, None)

async def run_vote(uid, m, secs):
    channel = tmp[uid]['vote_channel']; link = tmp[uid]['vote_link']
    cnt = tmp[uid]['vote_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🗳 **بدأ تصويت**\n👤 {name}\n📊 {cnt}\n📍 {channel}\n⚙️ {'⚡ فائق' if mode=='turbo' else f'🕐 {secs}ث'}")
    msg = await m.reply(f"🗳 جاري...", reply_markup=cancel_button())
    ok, fail, elapsed, cancelled = await am.mass_vote_captcha_turbo(uid, accs, channel, link, cnt, msg, mode=mode, seconds=secs)
    await send_log(f"🗳 **انتهى**\n👤 {name}\n✅ {ok}/{cnt} | ❌ {fail}")
    await msg.edit_text(f"🗳 **تم!**\n✅ {ok}/{cnt}", reply_markup=menu_vote())
    states.pop(uid, None); tmp.pop(uid, None)

async def run_vote_images(uid, m, secs):
    channel = tmp[uid]['vote_channel']; link = tmp[uid]['vote_link']
    cnt = tmp[uid]['vote_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🖼 **بدأ رشق أصوات بصور**\n👤 {name}\n📊 {cnt}\n📍 {channel}")
    msg = await m.reply(f"🖼 جاري...", reply_markup=cancel_button())
    ok, fail, elapsed, cancelled = await am.mass_vote_captcha_turbo(uid, accs, channel, link, cnt, msg, mode=mode, seconds=secs)
    await send_log(f"🖼 **انتهى**\n👤 {name}\n✅ {ok}/{cnt} | ❌ {fail}")
    await msg.edit_text(f"🖼 **تم!**\n✅ {ok}/{cnt} | ❌ {fail}", reply_markup=menu_vote())
    states.pop(uid, None); tmp.pop(uid, None)

async def run_vote_images_manual(uid, m, secs):
    channel = tmp[uid]['vote_channel']; link = tmp[uid]['vote_link']
    cnt = tmp[uid]['vote_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🚀 **بدأ رشق أصوات بصور (كابتشا يدوي)**\n👤 {name}\n📊 {cnt}\n📍 {channel}\n⚙️ {'⚡ فائق' if mode=='turbo' else f'🕐 {secs}ث'}")
    msg = await m.reply(f"🚀 جاري...\n⚠️ إذا جات كابتشا صورة راح توصلك في الخاص 👇", reply_markup=cancel_button())
    bot_client = getattr(send_log, "_client", None)
    if bot_client is None:
        return await msg.edit_text("❌ البوت ما جاهز")
    ok, fail, elapsed, cancelled = await mass_vote_manual_captcha(
        bot_client, am, uid, accs, channel, link, cnt, msg,
        mode=mode, seconds=secs
    )
    await send_log(f"🚀 **انتهى**\n👤 {name}\n✅ {ok}/{cnt} | ❌ {fail}")
    await msg.edit_text(f"🚀 **تم!**\n✅ {ok}/{cnt} | ❌ {fail}", reply_markup=menu_vote())
    states.pop(uid, None); tmp.pop(uid, None)

async def run_vote_strong(uid, m, secs):
    channel = tmp[uid]['vote_channel']; link = tmp[uid]['vote_link']
    cnt = tmp[uid]['vote_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🔥 **بدأ رشق تصويتات تناهيد**\n👤 {name}\n📊 {cnt}\n📍 {channel}\n⚙️ {'⚡ فائق' if mode=='turbo' else f'🕐 {secs}ث'}")
    msg = await m.reply("🔥 جاري...", reply_markup=cancel_button())
    ok, fail, elapsed, cancelled = await mass_vote_strong(uid, accs, channel, link, cnt, msg, mode=mode, seconds=secs)
    await send_log(f"🔥 **انتهى رشق تصويتات تناهيد**\n👤 {name}\n✅ {ok}/{cnt} | ❌ {fail}")
    await msg.edit_text(f"🔥 **تم!**\n✅ {ok}/{cnt} | ❌ {fail}", reply_markup=menu_vote())
    states.pop(uid, None); tmp.pop(uid, None)

async def run_ref(uid, m, secs):
    link = tmp[uid]['ref_link']; chs = tmp[uid].get('ref_channels', [])
    cnt = tmp[uid]['ref_count']
    accs = db.all_acc()[:cnt]
    name, username = await get_user_info(uid)
    mode = tmp[uid].get('rush_mode', 'seconds')
    await send_log(f"🚀 **بدأ رشق إحالات**\n👤 {name}\n📊 {cnt}\n🔗 {link}\n⚙️ {'⚡ فائق' if mode=='turbo' else f'🕐 {secs}ث'}")
    msg = await m.reply(f"🚀 جاري...", reply_markup=cancel_button())
    ok, fail, elapsed, _ = await am.mass_ref(uid, accs, link, chs, msg, mode, secs)
    await send_log(f"🚀 **انتهى**\n👤 {name}\n✅ {ok} | ❌ {fail}")
    await msg.edit_text(f"🚀 **تم!**\n✅ {ok} | ❌ {fail}", reply_markup=menu_ref())
    states.pop(uid, None); tmp.pop(uid, None)

async def main():
    print("="*40)
    print(f"🤖 بوت رشق الإحالات | 👑 {OWNER_IDS_TXT} | 📊 {db.count()}")
    print(f"🎨 ألوان الأزرار: {'✅' if _HAS_STYLE else '⚠️'}")
    # ⚡ البوت يشتغل فوراً — تحميل الجلسات يصير بالخلفية بدل ما يعلّق الاستجابة
    app = Client("bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN, workers=16)
    am.bot_app = app

    @app.on_message(filters.command("setlog"))
    async def setlog_cmd(c, m):
        if not is_owner(m.from_user.id):
            return await m.reply("⛔ للمالك فقط")
        db.set_log_chat(m.chat.id)
        await m.reply(f"✅ **تم ربط القروب كـ Log**\n🆔 `{m.chat.id}`")

    @app.on_message(filters.command("unsetlog"))
    async def unsetlog_cmd(c, m):
        if not is_owner(m.from_user.id):
            return await m.reply("⛔")
        db.set_setting("log_chat_id", "")
        await m.reply("✅ تم إلغاء الربط")

    @app.on_message(filters.command("logtest"))
    async def logtest_cmd(c, m):
        if not is_owner(m.from_user.id):
            return await m.reply("⛔")
        name, username = await get_user_info(m.from_user.id)
        await send_log(f"🧪 **تجربة اللوق**\n👤 {name} | {username}\n⏰ `{datetime.now().strftime('%H:%M:%S')}`")
        await m.reply("✅")

    @app.on_message(filters.command("start"))
    async def h(c, m): await start_msg(c, m)
    @app.on_message(filters.command("l"))
    async def l(c, m): await l_command(c, m)
    @app.on_message(filters.command("spam"))
    async def sp(c, m): await spam_command(c, m)
    @app.on_message()
    async def hm(c, m): await msg_handler(c, m)
    @app.on_callback_query()
    async def cb(c, cb): await cb_handler(c, cb)

    await app.start()
    me = await app.get_me()
    send_log._client = app
    print(f"✅ @{me.username}\n")

    async def _bg_load():
        try:
            n = await am.load_all()
            print(f"✅ {n} جلسة")
        except Exception as e:
            print(f"⚠️ load_all: {e}")
    asyncio.create_task(_bg_load())
    asyncio.create_task(v9_watchdog_loop())
    try:
        await send_log(f"🤖 **البوت اشتغل**\n👤 @{me.username}\n📊 {db.count()} حساب\n⏰ `{datetime.now().strftime('%H:%M:%S')}`")
    except: pass
    async def _auto_stop():
        # V9: الإيقاف التلقائي معطّل افتراضياً (كان يوقف البوت بعد RUN_MINUTES دقيقة)
        if (os.environ.get("ALLOW_AUTO_STOP") or "").strip() != "1":
            return
        try:
            mins = int(os.environ.get("RUN_MINUTES") or 0)
        except Exception:
            mins = 0
        if mins <= 0:
            return
        await asyncio.sleep(mins * 60)
        print(f"\u23f0 \u0627\u0646\u062a\u0647\u062a \u0645\u062f\u0629 \u0627\u0644\u062a\u0634\u063a\u064a\u0644 ({mins}) \u2014 \u0625\u064a\u0642\u0627\u0641")
        try:
            for _c in list(am.clients.values()):
                try:
                    await _c.stop()
                except Exception:
                    pass
            am.clients.clear()
        except Exception:
            pass
        try:
            await app.stop()
        except Exception:
            pass
        while True:
            await asyncio.sleep(3600)

    asyncio.create_task(_auto_stop())
    while True: await asyncio.sleep(1)

if __name__ == "__main__":
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    try: loop.run_until_complete(main())
    except KeyboardInterrupt: print("\n👋")
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback; traceback.print_exc()
    finally: loop.close()
# ═══ نهاية الملف ═══
