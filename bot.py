# -*- coding: utf-8 -*-
# بوت رشق الإحالات — النسخة الكاملة مع كابتشا يدوي + نشر قصص
# ═══ الجزء 1 من 4 ═══

import os, sys, subprocess, importlib.metadata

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
install_requirements()
print("⏳ تشغيل...\n")

import asyncio, sqlite3, time, random, base64, json, re, glob, zipfile, shutil
import inspect as _inspect
from datetime import datetime, timedelta
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ChatType
from pyrogram.errors import FloodWait, SessionPasswordNeeded, UserAlreadyParticipant, UserDeactivated
import logging

logging.basicConfig(level=logging.WARNING)

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", "0"))
if not API_ID or not API_HASH or not BOT_TOKEN or not OWNER_ID:
    raise RuntimeError("ناقص متغير في Railway Variables: API_ID / API_HASH / BOT_TOKEN / OWNER_ID")

# 👑 المالك الأساسي + المالك الثانوي (نفس الصلاحيات بالكامل)
# يمكن وضع أكثر من مالك بفاصلة: OWNER_ID_2=6127319282,123456789
_EXTRA_OWNERS_RAW = os.environ.get("OWNER_ID_2", "6127319282")
OWNER_IDS = [OWNER_ID]
for _x in re.split(r"[,;\s]+", str(_EXTRA_OWNERS_RAW or "")):
    _x = _x.strip()
    if _x.isdigit() and int(_x) not in OWNER_IDS:
        OWNER_IDS.append(int(_x))

def is_owner(uid):
    try: return int(uid) in OWNER_IDS
    except Exception: return False

RESET_DB = False

BASE = os.environ.get("DATA_DIR", "/data")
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

def KbBtn(text, callback_data=None, url=None, style=None):
    if _HAS_STYLE and style:
        try: return InlineKeyboardButton(text, callback_data=callback_data, url=url, style=style)
        except TypeError: pass
    return InlineKeyboardButton(text, callback_data=callback_data, url=url)

NORMAL_EMOJIS = ["👍", "👎", "❤️", "🔥", "🥰", "👏", "😁", "🤔", "🤯", "😱", "🤬", "😢", "🎉", "🤩", "🤮", "💩", "🙏", "👌", "😍", "💋", "🏆", "⚡️", "🍾", "💊", "😎", "🗿", "🆒", "💘", "🦄", "😘"]
SPECIAL_EMOJIS = ["🤍", "🖤", "🤎", "💜", "🧡", "💛", "💚", "💙", "❤️‍🔥", "🌟", "✨", "💫", "🎯", "🏅", "🥇", "🥈", "🥉", "🎖", "💪", "🤝", "🙌", "💢", "💥", "💦", "💨", "🌀", "🌈", "☀️", "💧", "💤", "🎵", "🎶", "🎧", "🎤", "🎬", "🎭", "🎨"]

class DB:
    def __init__(self):
        self.c = sqlite3.connect(DB_FILE, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.execute("CREATE TABLE IF NOT EXISTS acc (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, username TEXT, first_name TEXT, user_id INTEGER UNIQUE, session_string TEXT, two_step TEXT, created_at TEXT)")
        self.c.execute("CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY, expiry_date TEXT, added_by INTEGER, added_at TEXT)")
        self.c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        for _o in OWNER_IDS:
            self.c.execute("INSERT OR IGNORE INTO admins VALUES (?, NULL, ?, ?)", (_o, OWNER_ID, datetime.now().isoformat()))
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
        if not is_owner(uid):
            self.c.execute("DELETE FROM admins WHERE user_id=?", (uid,)); self.c.commit()
    def all_admins(self): return [dict(r) for r in self.c.execute("SELECT * FROM admins").fetchall()]
    def check_expired(self):
        now = datetime.now().isoformat()
        expired = self.c.execute("SELECT user_id FROM admins WHERE expiry_date IS NOT NULL AND expiry_date < ?", (now,)).fetchall()
        expired = [e for e in expired if not is_owner(e['user_id'])]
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

def solve_captcha_numbers(text):
    if not text: return None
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

def normalize_emoji(e):
    if not e: return ""
    return e.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u200d", "").strip()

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
    flat = []
    for item in buttons:
        if isinstance(item, (list, tuple)): flat.extend(list(item))
        else: flat.append(item)
    ranked = rank_captcha_buttons(flat, [{"raw": target_emoji, "emoji": None}])
    if ranked and ranked[0]["score"] >= 89:
        return ranked[0]["btn"]
    target_norm = normalize_emoji(target_emoji)
    for btn in flat:
        btn_text = (getattr(btn, "text", "") or "")
        if target_emoji in btn_text: return btn
        btn_norm = normalize_emoji(btn_text)
        if target_norm and target_norm in btn_norm: return btn
        for be in extract_all_emojis(btn_text):
            if normalize_emoji(be) == target_norm: return btn
    return None

def solve_math_captcha(text):
    if not text: return None
    m = re.search(r'(\d+)\s*([+\-*×x÷/])\s*(\d+)', text)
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

# ══════════════════════════════════════════════════════════════════
# 🎯 محلل كابتشا الإيموجي — يقرأ الرمز المطلوب ويطابقه فعلياً (بدون تخمين)
# ══════════════════════════════════════════════════════════════════
_CUSTOM_EMOJI_CACHE = {}

def _u16_slice(text, offset, length):
    """قص مقطع من النص بإزاحة تليجرام (UTF-16)"""
    if not text or offset is None or not length or length <= 0:
        return ""
    try:
        raw = text.encode("utf-16-le", "ignore")
        seg = raw[offset * 2:(offset + length) * 2].decode("utf-16-le", "ignore")
        if seg and seg.strip():
            return seg
    except Exception:
        pass
    try:
        return text[offset:offset + length]
    except Exception:
        return ""

def _clean_txt(s):
    if s is None: return ""
    s = str(s)
    s = s.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u200d", "")
    s = s.replace("\u2060", "").replace("\u00a0", " ")
    return s.strip()

def _looks_custom_emoji(e):
    if getattr(e, "custom_emoji_id", None): return True
    t = getattr(e, "type", None)
    return getattr(t, "name", "") == "CUSTOM_EMOJI"

def message_entities(msg):
    ents = []
    for name in ("entities", "caption_entities"):
        try:
            v = getattr(msg, name, None)
            if v: ents.extend(list(v))
        except Exception: pass
    return ents

def custom_emoji_parts(msg):
    """أجزاء إيموجي البريميوم داخل الرسالة: [(الرمز البديل, الإزاحة, custom_emoji_id)]"""
    text = (getattr(msg, "text", None) or getattr(msg, "caption", None) or "")
    out = []
    for e in message_entities(msg):
        if not _looks_custom_emoji(e): continue
        out.append((_u16_slice(text, getattr(e, "offset", 0), getattr(e, "length", 0)),
                    getattr(e, "offset", 0) or 0,
                    getattr(e, "custom_emoji_id", None)))
    out.sort(key=lambda x: x[1])
    return out

def keyboard_rows(msg):
    """صفوف الأزرار (inline أو reply) — يمنع الانهيار عند لوحة الردود"""
    kb = getattr(msg, "reply_markup", None)
    if kb is None: return []
    rows = getattr(kb, "inline_keyboard", None)
    if not rows: rows = getattr(kb, "keyboard", None)
    return list(rows or [])

def keyboard_buttons(msg):
    """يرجع (الأزرار, النوع): inline أو reply أو none — يدعم لوحة الردود"""
    kb = getattr(msg, "reply_markup", None)
    if kb is None: return [], "none"
    rows = getattr(kb, "inline_keyboard", None)
    if rows:
        return [b for row in rows for b in row if b is not None], "inline"
    rows = getattr(kb, "keyboard", None)
    if rows:
        return [b for row in rows for b in row if b is not None], "reply"
    return [], "none"

def _is_emoji_cp(cp):
    return (0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or
            0x2B00 <= cp <= 0x2BFF or 0x1F1E6 <= cp <= 0x1F1FF or
            0x2190 <= cp <= 0x21FF or 0x2900 <= cp <= 0x297F or
            0x00A9 == cp or 0x00AE == cp or 0x203C == cp or 0x2049 == cp or
            0x2122 == cp or 0x2139 == cp or 0x3030 == cp or
            cp in (0x2764, 0x2763, 0x2B50, 0x2B55, 0x25AA, 0x25AB, 0x25FE, 0x25FD))

def emoji_tokens(text):
    """يستخرج كل الإيموجيات من نص (مع دعم ZWJ)"""
    toks, cur = [], ""
    for ch in (text or ""):
        if _is_emoji_cp(ord(ch)) or (ch in ("\ufe0f", "\u200d") and cur):
            cur += ch
        else:
            c = _clean_txt(cur)
            if c: toks.append(c)
            cur = ""
    c = _clean_txt(cur)
    if c: toks.append(c)
    return toks

def rank_captcha_buttons(buttons, targets):
    """يرتب الأزرار حسب دقة المطابقة مع الرمز المطلوب (100 = مطابقة مؤكدة)"""
    scored = []
    t_texts, t_emojis = [], []
    for t in targets:
        raw = _clean_txt(t.get("raw"))
        if raw: t_texts.append(raw)
        emo = _clean_txt(t.get("emoji"))
        if emo: t_emojis.append(emo)
        for e in emoji_tokens(t.get("raw")):
            if e not in t_emojis: t_emojis.append(e)
    for btn in buttons:
        btext = getattr(btn, "text", "") or ""
        if not isinstance(btext, str): btext = str(btext)
        bclean = _clean_txt(btext)
        b_emojis = emoji_tokens(btext)
        best, why = 0, ""
        for tt in t_texts:
            if bclean and bclean == tt: best, why = max((best, why), (100, "تطابق تام"))
            elif tt and tt in bclean:   best, why = max((best, why), (93, "الزر يحتوي الرمز"))
            elif bclean and len(bclean) >= 2 and bclean in tt:
                best, why = max((best, why), (89, "الرمز يحتوي الزر"))
        for te in t_emojis:
            if te in b_emojis: best, why = max((best, why), (96, "إيموجي مطابق"))
            else:
                for be in b_emojis:
                    if _clean_txt(be)[:1] and _clean_txt(be)[:1] == _clean_txt(te)[:1]:
                        best, why = max((best, why), (74, "نفس عائلة الإيموجي"))
        if best == 0:
            for tt in t_texts:
                if not tt: continue
                try:
                    import difflib as _dl
                    r = _dl.SequenceMatcher(None, bclean, tt).ratio()
                except Exception:
                    r = 0
                if r >= 0.6: best, why = max((best, why), (int(65 * r), "تشابه نصي"))
        scored.append({"score": best, "btn": btn, "why": why, "text": btext})
    scored.sort(key=lambda x: -x["score"])
    return scored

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

# ══════════════════════════════════════════════════════════════════
# 👑 المالكون (الأساسي + الثانوي) — كلهم نفس الصلاحيات
# ══════════════════════════════════════════════════════════════════
def bot_client():
    """بوت الإدارة (اللي يرسل للمالكين)"""
    return getattr(send_log, "_client", None)

def owners_text():
    return " / ".join(str(o) for o in OWNER_IDS)

# ══════════════════════════════════════════════════════════════════
# 🔐 إنقاذ الكابتشا — إذا البوت ما عرف يحلها تروح للمالك،
#     وأول جواب يختاره ينطبق على باقي الحسابات تلقائياً
# ══════════════════════════════════════════════════════════════════
try:
    CAPTCHA_TIMEOUT = int(os.environ.get("CAPTCHA_TIMEOUT", "300") or 300)
except Exception:
    CAPTCHA_TIMEOUT = 300
CAPTCHA_SKIP_COOLDOWN = 90  # بعد «تخطي» ما نزعج المالك بنفس الكابتشا فوراً
captcha_queue = {}       # token -> {"result":..., "choices":[...], "kind":...}
captcha_prompts = {}     # token -> [(chat_id, msg_id)]
captcha_text_wait = {}   # owner_uid -> token
captcha_locks = {}       # key -> asyncio.Lock
captcha_saved_mem = {}   # key -> آخر جواب محفوظ بالذاكرة
captcha_skip_until = {}  # key -> وقت انتهاء التخطي

def _cap_key(k):
    return f"cap2_{abs(hash(str(k))) % 1000000}"

def save_captcha_answer(key, answer):
    try:
        if isinstance(answer, str): answer = {"emoji": answer}
        if not isinstance(answer, dict): return
        db.set_setting(_cap_key(key), json.dumps(answer, ensure_ascii=False))
        captcha_saved_mem[str(key)] = answer
    except Exception as e:
        print(f"⚠️ save_captcha: {e}")

def get_captcha_answer(key):
    try:
        if str(key) in captcha_saved_mem: return captcha_saved_mem[str(key)]
        v = db.get_setting(_cap_key(key))
        if not v: return None
        try: return json.loads(v)
        except Exception: return {"emoji": str(v)}
    except Exception:
        return None

def captcha_choices(msg):
    """(النوع, الخيارات) — يدعم الأزرار المدمجة ولوحة الردود"""
    if msg is None: return "none", []
    btns, kind = keyboard_buttons(msg)
    out = []
    for i, b in enumerate(btns):
        out.append({"idx": i, "btn": b, "text": (getattr(b, "text", "") or "").strip()})
    return ("none" if not out else kind), out

def match_saved_choice(choices, saved):
    """يطابق جواب محفوظ مع أزرار كابتشا جديدة"""
    if not choices or not saved: return None
    if isinstance(saved, str):
        try: saved = json.loads(saved)
        except Exception: saved = {"emoji": saved}
    if not isinstance(saved, dict): return None
    emo = _clean_txt(saved.get("emoji") or "")
    txt = _clean_txt(saved.get("text") or "")
    if emo:
        for o in choices:
            for e in emoji_tokens(o["text"]):
                if _clean_txt(e) == emo: return o
        for o in choices:
            if emo and emo in _clean_txt(o["text"]): return o
    if txt:
        for o in choices:
            if _clean_txt(o["text"]) == txt: return o
        for o in choices:
            t2 = _clean_txt(o["text"])
            if t2 and (txt in t2 or t2 in txt): return o
    idx = saved.get("idx")
    if isinstance(idx, int) and 0 <= idx < len(choices):
        return choices[idx]
    return None

async def tap_choice(user_client, msg, bot_username, kind, opt):
    """يضغط الخيار المطلوب على حساب مستخدم"""
    btn = opt.get("btn")
    if btn is None: return False
    try:
        if kind == "reply":
            txt = (getattr(btn, "text", "") or "").strip()
            if not txt: return False
            await user_client.send_message(bot_username, txt)
            await asyncio.sleep(0.6); return True
        cb = getattr(btn, "callback_data", None)
        if cb:
            await user_client.request_callback_answer(bot_username, msg.id, cb)
            await asyncio.sleep(0.6); return True
        txt = (getattr(btn, "text", "") or "").strip()
        if txt:
            await msg.click(txt); await asyncio.sleep(0.6); return True
    except Exception as e:
        print(f"⚠️ tap_choice: {e}")
    return False

async def ask_owners_captcha(bot, user_client, target_msg, bot_username, name="", reason=""):
    """يبعت صورة الكابتشا + خياراتها لكل المالكين. أول جواب يفوز.
    يرجع {"choice": opt} أو {"text": "..."} أو None (تخطي / انتهى الوقت)"""
    kind, choices = captcha_choices(target_msg)
    token = f"{int(time.time()*1000)}{random.randint(10,99)}"
    entry = {"result": None, "created": time.time(), "choices": choices, "kind": kind}
    captcha_queue[token] = entry
    captcha_prompts[token] = []

    rows, row = [], []
    for o in choices[:12]:
        lab = o["text"] or f"#{o['idx']+1}"
        row.append(InlineKeyboardButton(f"{o['idx']+1}. {lab}"[:60],
                                        callback_data=f"capck_{token}_{o['idx']}"))
        if len(row) == 3:
            rows.append(row); row = []
    if row: rows.append(row)
    rows.append([InlineKeyboardButton("⏭ تخطي", callback_data=f"capck_{token}_skip")])
    markup = InlineKeyboardMarkup(rows)

    head = (
        "🔐 <b>كابتشا — البوت ما عرف يحلها</b>\n\n"
        f"👤 <b>الحساب:</b> <code>{name or '؟'}</code>\n"
        f"🤖 <b>البوت:</b> <code>@{bot_username}</code>\n"
    )
    if reason: head += f"🤔 <b>السبب:</b> {reason}\n"
    if choices:
        head += "\n👇 <b>اضغط الخيار الصح — جوابك ينحفظ وينطبق على باقي الحسابات.</b>\n✍️ أو أرسل الجواب كنص."
    else:
        head += "\n✍️ <b>أرسل الجواب كنص هنا.</b>"

    sent = 0
    for owner in OWNER_IDS:
        m = None
        try:
            if target_msg is not None and getattr(target_msg, "photo", None) is not None:
                try:
                    m = await bot.send_photo(owner, target_msg.photo.file_id,
                                             caption=head, reply_markup=markup)
                except Exception as e:
                    print(f"⚠️ cap photo(file_id): {e}")
                    m = None
                if m is None and user_client is not None:
                    try:
                        path = f"{TEMP}/cap_{token}_{owner}.jpg"
                        got = await user_client.download_media(target_msg, file_name=path)
                        if got:
                            m = await bot.send_photo(owner, got, caption=head, reply_markup=markup)
                            try: os.remove(got)
                            except Exception: pass
                    except Exception as e:
                        print(f"⚠️ cap photo(dl): {e}")
                        m = None
            if m is None:
                m = await bot.send_message(owner, head, reply_markup=markup)
        except Exception as e:
            print(f"⚠️ cap send {owner}: {e}")
            m = None
        if m is not None:
            sent += 1
            captcha_prompts[token].append((owner, m.id))
            captcha_text_wait[owner] = token

    if not sent:
        captcha_queue.pop(token, None); captcha_prompts.pop(token, None)
        return None

    deadline = time.time() + max(30, CAPTCHA_TIMEOUT)
    out = None
    while time.time() < deadline:
        await asyncio.sleep(0.4)
        r = entry.get("result")
        if r == "skip":
            out = None; break
        if r:
            out = r; break

    for (chat_id, mid) in captcha_prompts.get(token, []):
        try: await bot.edit_message_reply_markup(chat_id, mid, reply_markup=None)
        except Exception: pass
        if captcha_text_wait.get(chat_id) == token: captcha_text_wait.pop(chat_id, None)
    captcha_prompts.pop(token, None)
    captcha_queue.pop(token, None)
    return out

async def rescue_captcha_with_owner(bot, user_client, target_msg, bot_username,
                                    name="", cache_key=None, reason=""):
    """جواب محفوظ → وإلا سؤال المالكين. يرجع (ok, desc, saved)"""
    key = cache_key or bot_username
    bot = bot or bot_client()
    if target_msg is None:
        return False, f"❌ {name} - ماكو رسالة كابتشا", None
    if bot is None:
        return False, f"❌ {name} - بوت الإدارة مو جاهز", None

    kind, choices = captcha_choices(target_msg)
    lock = captcha_locks.get(key)
    if lock is None:
        lock = asyncio.Lock(); captcha_locks[key] = lock

    # 0) المالك تخطى نفس الكابتشا قبل شوي؟
    if captcha_skip_until.get(key, 0) > time.time():
        return False, f"❌ {name} - متخطاة (بانتظار جواب جديد)", None

    # 1) جواب محفوظ من قبل؟ نطبقه على طول
    saved = get_captcha_answer(key)
    pick = match_saved_choice(choices, saved)
    if pick and await tap_choice(user_client, target_msg, bot_username, kind, pick):
        return True, f"✅ {name} - جواب محفوظ", saved

    # 2) سؤال المالكين — واحد بس بالمرة (الباقي ينتظرون الجواب)
    async with lock:
        saved = get_captcha_answer(key)
        pick = match_saved_choice(choices, saved)
        if pick and await tap_choice(user_client, target_msg, bot_username, kind, pick):
            return True, f"✅ {name} - جواب محفوظ", saved

        if captcha_skip_until.get(key, 0) > time.time():
            return False, f"❌ {name} - متخطاة (بانتظار جواب جديد)", None

        ans = await ask_owners_captcha(bot, user_client, target_msg, bot_username, name, reason)
        if not ans:
            captcha_skip_until[key] = time.time() + CAPTCHA_SKIP_COOLDOWN
            return False, f"❌ {name} - ما وصل جواب (تخطي)", None

        if ans.get("text") and not ans.get("choice"):
            txt = str(ans["text"]).strip()
            if not txt: return False, f"❌ {name} - جواب فاضي", None
            try:
                await user_client.send_message(bot_username, txt)
                await asyncio.sleep(0.6)
            except Exception as e:
                return False, f"❌ {name} - {type(e).__name__}", None
            data = {"text": txt}
            save_captcha_answer(key, data)
            return True, f"✅ {name} - يدوي: {txt}", data

        opt = ans.get("choice")
        if not opt:
            return False, f"❌ {name} - جواب غير مفهوم", None
        if not await tap_choice(user_client, target_msg, bot_username, kind, opt):
            return False, f"❌ {name} - فشل الضغط", None
        emos = emoji_tokens(opt.get("text") or "")
        data = {"emoji": (emos[0] if emos else ""),
                "text": opt.get("text") or "",
                "idx": opt.get("idx")}
        save_captcha_answer(key, data)
        lab = _clean_txt(data.get("emoji") or data.get("text") or "") or "؟"
        return True, f"✅ {name} - يدوي: {lab}", data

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
        for btn_text, callback_data in buttons_data:
            current_row.append(
                InlineKeyboardButton(btn_text, callback_data=f"capans_{callback_data}")
            )
            if len(current_row) == 3:
                rows.append(current_row)
                current_row = []
        if current_row:
            rows.append(current_row)

        markup = InlineKeyboardMarkup(rows)
        text = (
            f"🔐 **كابتشا يدوية**\n\n"
            f"👤 الحساب: `{caption}`\n"
            f"🤖 البوت: `{bot_username}`\n\n"
            f"👇 **اضغط على الزر الصحيح:**"
        )

        msg = None

        # محاولة 1: إرسال الصورة بـ file_id مباشرة
        if target_msg and target_msg.photo:
            try:
                msg = await bot_client.send_photo(
                    chat_id=OWNER_ID,
                    photo=target_msg.photo.file_id,
                    caption=text,
                    reply_markup=markup
                )
                print(f"[{caption}] ✅ صورة أُرسلت (file_id)")
            except Exception as e:
                print(f"[{caption}] ⚠️ إرسال مباشر فشل: {e}")
                msg = None

        # محاولة 2: تنزيل الصورة ورفعها
        if not msg and user_client and target_msg and target_msg.photo:
            try:
                temp_path = f"{TEMP}/cap_{int(time.time())}_{abs(hash(caption)) % 10000}.jpg"
                file_path = await user_client.download_media(target_msg, file_name=temp_path)
                msg = await bot_client.send_photo(
                    chat_id=OWNER_ID,
                    photo=file_path,
                    caption=text,
                    reply_markup=markup
                )
                try: os.remove(file_path)
                except: pass
                print(f"[{caption}] ✅ صورة أُرسلت (تنزيل)")
            except Exception as e:
                print(f"[{caption}] ⚠️ تنزيل/رفع فشل: {e}")
                msg = None

        # محاولة 3: نص فقط
        if not msg:
            try:
                msg = await bot_client.send_message(
                    chat_id=OWNER_ID,
                    text=text + "\n\n⚠️ (تعذر جلب الصورة)",
                    reply_markup=markup
                )
            except Exception as e:
                print(f"[{caption}] ❌ فشل كامل: {e}")
                return None

        # سجّل الانتظار بمفتاح msg.id — يدعم تعدد الكابتشات
        pending_captchas[msg.id] = {
            "result": None,
            "caption": caption,
            "created_at": time.time()
        }

        print(f"[{caption}] ⏳ بانتظار اختيارك (msg_id: {msg.id})...")

        # انتظار بلا حدود
        while True:
            await asyncio.sleep(0.3)
            data = pending_captchas.get(msg.id)
            if not data:
                return None
            if data.get("result") is not None:
                result = data["result"]
                try:
                    await bot_client.edit_message_reply_markup(
                        chat_id=OWNER_ID,
                        message_id=msg.id,
                        reply_markup=None
                    )
                except: pass
                pending_captchas.pop(msg.id, None)
                return result

    except Exception as e:
        print(f"⚠️ send_captcha: {e}")
        return None

# ═══════════════════════════════════════════════════════════
# 🖱 ضغط على الزر
# ═══════════════════════════════════════════════════════════
async def click_btn_by_text(user_client, msg, bot_username, target_text):
    btns, kind = keyboard_buttons(msg)
    if not btns: return False
    for btn in btns:
        btext = getattr(btn, "text", "") or ""
        if target_text in btext or btext == target_text:
            if kind == "reply":
                try:
                    await user_client.send_message(bot_username, btext.strip()); await asyncio.sleep(0.3); return True
                except: return False
            try:
                await msg.click(btext); await asyncio.sleep(0.3); return True
            except:
                try:
                    await user_client.request_callback_answer(bot_username, msg.id, getattr(btn, "callback_data", None))
                    await asyncio.sleep(0.3); return True
                except: pass
    return False

async def click_btn_obj(user_client, msg, bot_username, btn):
    kind = keyboard_buttons(msg)[1]
    if kind == "reply":
        try:
            await user_client.send_message(bot_username, (getattr(btn, "text", "") or "").strip())
            await asyncio.sleep(0.3); return True
        except: return False
    try:
        await user_client.request_callback_answer(bot_username, msg.id, getattr(btn, "callback_data", None))
        await asyncio.sleep(0.3); return True
    except:
        try:
            if getattr(btn, "text", None):
                await msg.click(btn.text); await asyncio.sleep(0.3); return True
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
                await asyncio.sleep(0.3)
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
        await asyncio.sleep(2)

        # جلب رسالة الكابتشا
        target_msg = None
        async for msg in user_client.get_chat_history(bot_username, limit=15):
            if msg.date and msg.date.timestamp() < send_time - 15: continue
            if msg.reply_markup or msg.photo:
                target_msg = msg
                break

        if not target_msg:
            return False, f"❌ {name} - البوت ما رد", None

        text = target_msg.text or target_msg.caption or ""
        buttons = keyboard_rows(target_msg)

        # 1) رياضيات
        result = solve_math_captcha(text)
        if result is not None:
            if await click_btn_by_text(user_client, target_msg, bot_username, str(result)):
                await asyncio.sleep(0.5)
                return True, f"✅ {name} - رياضيات", prev_answer

        # 2) إيموجي بنص
        target = extract_target_emoji(text)
        if target:
            btn = find_emoji_button(buttons, target)
            if btn:
                if await click_btn_obj(user_client, target_msg, bot_username, btn):
                    await asyncio.sleep(0.5)
                    return True, f"✅ {name} - إيموجي", prev_answer

        # 3) رقم
        code = solve_captcha_numbers(text)
        if code and not is_emoji_captcha_text(text):
            if await click_btn_by_text(user_client, target_msg, bot_username, code):
                await asyncio.sleep(0.5)
                return True, f"✅ {name} - رقم", prev_answer

        # 4) ما عرف يحلها → تروح للمالكين، وأول جواب يختاره ينطبق على الباقي
        ok, desc, saved = await rescue_captcha_with_owner(
            bot_client, user_client, target_msg, bot_username,
            name=name, cache_key=vote_link, reason="كابتشا غير واضحة"
        )
        if ok:
            return True, desc, saved
        return False, desc, None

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
            # انتظر 3 ثواني بين الدفعات
            elapsed = time.time() - batch_start
            if elapsed < 3.0 and idx < len(accs):
                await asyncio.sleep(3.0 - elapsed)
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
# ═══ بداية الجزء 3 ═══

class AM:
    def __init__(self): self.clients={}
    async def send_code(self, phone):
        try:
            phone=phone.strip().replace(" ","")
            if not phone.startswith("+"): phone="+"+phone
            c=Client(f"{SESSIONS}/p_{int(time.time())}", api_id=API_ID, api_hash=API_HASH, in_memory=False)
            await c.connect(); s=await c.send_code(phone)
            return {"ok":True, "client":c, "hash":s.phone_code_hash}
        except Exception as e: return {"ok":False, "err":str(e)}
    async def sign_in(self, c, phone, h, code):
        try:
            u=await c.sign_in(phone, h, code); ses=await c.export_session_string()
            db.add_acc(phone, u.username, u.first_name, u.id, enc(ses)); self.clients[u.id]=c
            return {"ok":True, "name":u.first_name}
        except SessionPasswordNeeded: return {"ok":False, "need_pass":True, "client":c}
        except Exception as e: return {"ok":False, "err":str(e)}
    async def check_pass(self, c, pw):
        try:
            u=await c.check_password(pw); ses=await c.export_session_string()
            db.add_acc("", u.username, u.first_name, u.id, enc(ses), pw); self.clients[u.id]=c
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
        db.del_acc_by_uid(uid)
        self.remove_account_session(uid)
    async def get_client(self, uid):
        if uid in self.clients:
            try:
                await self.clients[uid].get_me()
                return self.clients[uid]
            except UserDeactivated:
                await self.handle_deactivated(uid); return None
            except Exception:
                try: del self.clients[uid]
                except: pass
        a = db.get_by_uid(uid)
        if a and a['session_string']:
            try:
                c = Client(f"{SESSIONS}/c_{uid}", api_id=API_ID, api_hash=API_HASH, session_string=dec(a['session_string']))
                await c.start(); self.clients[uid] = c; return c
            except UserDeactivated:
                await self.handle_deactivated(uid); return None
            except Exception: pass
        return None
    async def load_all(self):
        accs = db.all_acc()
        if not accs:
            return 0
        semaphore = asyncio.Semaphore(5)
        async def start_one(a):
            uid = a['user_id']
            name = a.get('first_name') or a.get('phone') or str(uid)
            async with semaphore:
                try:
                    c = Client(
                        f"{SESSIONS}/l_{uid}",
                        api_id=API_ID,
                        api_hash=API_HASH,
                        session_string=dec(a['session_string'])
                    )
                    await c.start()
                    return ("ok", uid, c, name, None)
                except UserDeactivated:
                    return ("deactivated", uid, None, name, None)
                except Exception as e:
                    return ("error", uid, None, name, str(e))
        results = await asyncio.gather(*(start_one(a) for a in accs))
        loaded = 0
        removed = 0
        for status, uid, client, name, error in results:
            if status == "ok":
                self.clients[uid] = client
                loaded += 1
            elif status == "deactivated":
                removed += 1
                await self.handle_deactivated(uid)
                print(f"🗑 حذف جلسة معطلة: {name} | {uid}")
            else:
                print(f"⚠️ تعذر تشغيل جلسة {name} | {uid}: {error}")
        if removed:
            print(f"🧹 تم تنظيف {removed} جلسة معطلة")
        print(f"⚡ اكتمل تحميل الجلسات: {loaded}/{len(accs)} (5 اتصالات بالتوازي)")
        return loaded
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
            return True, f"✅ {me.first_name}", me.id
        except UserDeactivated:
            try: await temp_client.stop()
            except: pass
            return False, "الحساب محذوف أو معطل", None
        except Exception as e:
            return False, str(e), None
    async def join_ch(self, client, channel):
        try: await client.join_chat(channel.strip() if channel.startswith("@") else "@"+channel.strip()); return True
        except UserAlreadyParticipant: return True
        except FloodWait as e: await asyncio.sleep(0.3); return await self.join_ch(client, channel)
        except: return False
    async def click_button_by_text(self, client, msg, bot_username, target_text):
        btns, kind = keyboard_buttons(msg)
        if not btns: return False
        target_text = str(target_text or "")
        target_clean = _clean_txt(target_text)
        for btn in btns:
            btext = getattr(btn, "text", "") or ""
            if not isinstance(btext, str): btext = str(btext)
            if (target_text and target_text in btext) or (target_clean and _clean_txt(btext) == target_clean):
                if kind == "reply":
                    try:
                        await client.send_message(bot_username, btext.strip())
                        await asyncio.sleep(0.3); return True
                    except Exception:
                        return False
                try:
                    await msg.click(btext); await asyncio.sleep(0.3); return True
                except Exception:
                    try:
                        await client.request_callback_answer(bot_username, msg.id, getattr(btn, "callback_data", None))
                        await asyncio.sleep(0.3); return True
                    except Exception:
                        pass
        return False
    async def click_button_obj(self, client, msg, bot_username, btn):
        try:
            await client.request_callback_answer(bot_username, msg.id, getattr(btn, "callback_data", None))
            await asyncio.sleep(0.3); return True
        except:
            try:
                if btn.text:
                    await msg.click(btn.text); await asyncio.sleep(0.3); return True
            except: pass
        return False
    async def solve_captcha_buttons(self, client, bot_username, name="", cache_key=None):
        try:
            await asyncio.sleep(0.5)
            last_cap = None
            async for msg in client.get_chat_history(bot_username, limit=12):
                if not msg.text and not msg.caption: continue
                text = msg.text or msg.caption or ""
                btns, kb_kind = keyboard_buttons(msg)
                if btns and last_cap is None: last_cap = msg
                result = solve_math_captcha(text)
                if result is not None:
                    if await self.click_button_by_text(client, msg, bot_username, str(result)): return True, f"✅ {name} - رياضيات: {result}"
                target_emoji = extract_emoji_from_captcha(text)
                if target_emoji:
                    if await self.click_button_by_text(client, msg, bot_username, target_emoji): return True, f"✅ {name} - إيموجي: {target_emoji}"
                if btns and (is_emoji_captcha_text(text) or custom_emoji_parts(msg)):
                    ok, desc = await self.solve_emoji_captcha_precise(client, bot_username, msg, name)
                    if ok: return True, desc
                code = solve_captcha_numbers(text)
                if code:
                    if await self.click_button_by_text(client, msg, bot_username, code): return True, f"✅ {name} - رقم: {code}"
            # ما عرف يحلها → تروح للمالكين
            if last_cap is not None:
                ok, desc, _saved = await rescue_captcha_with_owner(
                    bot_client(), client, last_cap, bot_username,
                    name=name, cache_key=cache_key or bot_username,
                    reason="ما عرفت أحلها تلقائياً"
                )
                return ok, desc
            return True, f"✅ {name} - بدون كابتشا"
        except Exception as e: return False, f"❌ {name} - {str(e)}"
    async def do_ref_with_captcha(self, client, bot_link, channels, name=""):
        try:
            if channels:
                for ch in channels: await self.join_ch(client, ch)
            link = bot_link.replace("https://t.me/","").replace("http://t.me/","")
            if "?" in link:
                bot_username, param = link.split("?",1); bot_username = bot_username.strip(); start_param = param.replace("start=","").strip()
            else: bot_username = link.strip(); start_param = ""
            await client.send_message(bot_username, f"/start {start_param}" if start_param else "/start")
            await asyncio.sleep(0.5)
            return await self.solve_captcha_buttons(client, bot_username, name, cache_key=bot_link)
        except Exception as e: return False, f"❌ {name} - {str(e)}"
    async def mass_ref_with_captcha(self, uid, accs, link, channels, msg=None):
        async def func(c, name): return await self.do_ref_with_captcha(c, link, channels, name)
        return await self.mass_execute(uid, accs, func, msg, "🚀🔐", 100)
    async def vote_with_captcha_buttons(self, client, channel, vote_link, name=""):
        try:
            await self.join_ch(client, channel); await asyncio.sleep(0.3)
            link = vote_link.replace("https://t.me/","").replace("http://t.me/","")
            if "?" not in link: return False, f"❌ {name} - رابط غير صالح"
            bot_username, param = link.split("?", 1)
            bot_username = bot_username.strip(); start_param = param.replace("start=", "").strip()
            send_time = time.time()
            await client.send_message(bot_username, f"/start {start_param}")
            await asyncio.sleep(1.2)
            target_msg = None
            async for msg in client.get_chat_history(bot_username, limit=10):
                if msg.date and msg.date.timestamp() < send_time - 5: continue
                text = msg.text or msg.caption or ""
                if msg.reply_markup and text:
                    target_msg = msg; break
            if not target_msg: return True, f"✅ {name} - بدون كابتشا"
            text = target_msg.text or target_msg.caption or ""
            buttons, kb_kind = keyboard_buttons(target_msg)
            result = solve_math_captcha(text)
            if result is not None:
                if await self.click_button_by_text(client, target_msg, bot_username, str(result)):
                    await asyncio.sleep(0.5); return True, f"✅ {name} - رياضيات: {result}"
            if buttons and (is_emoji_captcha_text(text) or custom_emoji_parts(target_msg)):
                ok, desc = await self.solve_emoji_captcha_precise(client, bot_username, target_msg, name)
                if ok: return True, desc
                # ما عرف → تروح للمالكين
                ok2, desc2, _saved = await rescue_captcha_with_owner(
                    bot_client(), client, target_msg, bot_username,
                    name=name, cache_key=vote_link, reason=desc
                )
                return ok2, desc2
            target = extract_target_emoji(text)
            if target:
                btn = find_emoji_button(buttons, target)
                if btn:
                    if await self.click_button_obj(client, target_msg, bot_username, btn):
                        await asyncio.sleep(0.5); return True, f"✅ {name} - إيموجي: {target}"
            code = solve_captcha_numbers(text)
            if code:
                if await self.click_button_by_text(client, target_msg, bot_username, code):
                    await asyncio.sleep(0.5); return True, f"✅ {name} - رقم: {code}"
            if buttons:
                ok, desc, _saved = await rescue_captcha_with_owner(
                    bot_client(), client, target_msg, bot_username,
                    name=name, cache_key=vote_link, reason="نوع الكابتشا غير معروف"
                )
                return ok, desc
            return True, f"✅ {name} - بدون كابتشا"
        except Exception as e:
            return False, f"❌ {name} - {str(e)}"
    async def _latest_bot_message(self, client, bot_username, after_id=None):
        """أحدث رسالة من البوت (أو أول رسالة أحدث من after_id)"""
        try:
            async for m in client.get_chat_history(bot_username, limit=8):
                if after_id is not None and m.id <= after_id:
                    break
                if (getattr(m, "text", None) or getattr(m, "caption", None)):
                    return m
        except Exception:
            pass
        return None

    async def _resolve_premium_targets(self, client, msg):
        """يحوّل إيموجي البريميوم إلى رمز قابل للمطابقة: البديل النصي + الإيموجي الحقيقي"""
        targets = []
        for seg, _off, cid in custom_emoji_parts(msg):
            emo = None
            if cid:
                if cid in _CUSTOM_EMOJI_CACHE:
                    emo = _CUSTOM_EMOJI_CACHE[cid]
                else:
                    try:
                        st = await client.get_custom_emoji_stickers([cid])
                        emo = getattr(st[0], "emoji", None) if st else None
                    except Exception:
                        emo = None
                    _CUSTOM_EMOJI_CACHE[cid] = emo
            targets.append({"raw": seg or "", "emoji": emo})
        if not targets:
            t = extract_target_emoji((getattr(msg, "text", None) or getattr(msg, "caption", None) or ""))
            if t: targets.append({"raw": t, "emoji": None})
        return targets

    async def tap_keyboard_button(self, client, msg, bot_username, btn, kind):
        """زر inline أو reply — الضغط الفعلي"""
        try:
            if kind == "reply":
                txt = (getattr(btn, "text", "") or "").strip()
                if not txt: return False
                await client.send_message(bot_username, txt)
                return True
            cb = getattr(btn, "callback_data", None)
            if cb is not None:
                await client.request_callback_answer(bot_username, msg.id, cb)
                return True
            txt = (getattr(btn, "text", "") or "").strip()
            if txt:
                await msg.click(txt)
                return True
        except FloodWait as e:
            try: await asyncio.sleep(min(int(getattr(e, "value", 3) or 3), 10))
            except Exception: await asyncio.sleep(3)
            return False
        except Exception:
            return False
        return False

    async def solve_emoji_captcha_precise(self, client, bot_username, start_msg=None, name="", max_clicks=3):
        """حل كابتشا الإيموجي بالقراءة والمطابقة الفعلية.
        البوت يعطي 3 محاولات فقط، لذلك ما نضغط أي زر إلا إذا كان مطابق للرمز المطلوب."""
        clicks = 0
        attempted = set()
        cur = start_msg
        try:
            while clicks < max_clicks:
                if cur is None:
                    cur = await self._latest_bot_message(client, bot_username)
                if cur is None:
                    return True, f"✅ {name} - لا كابتشا"
                text = (getattr(cur, "text", None) or getattr(cur, "caption", None) or "")
                buttons, kind = keyboard_buttons(cur)
                if not buttons:
                    return True, f"✅ {name} - تم التحقق"
                if not is_emoji_captcha_text(text) and not custom_emoji_parts(cur):
                    return True, f"✅ {name} - تم التحقق"
                targets = await self._resolve_premium_targets(client, cur)
                if not targets:
                    return False, f"⚠️ {name} - ما كدرت أقرأ الرمز (ما خمّنت)"
                ranked = rank_captcha_buttons(buttons, targets)
                if not ranked:
                    return False, f"⚠️ {name} - ما أكو أزرار"
                pick = None
                for cand in ranked:
                    if cand["text"] in attempted: continue
                    if cand["score"] >= 60:
                        pick = cand; break
                if pick is None:
                    return False, f"⚠️ {name} - الرمز غير واضح (ما خمّنت)"
                attempted.add(pick["text"])
                ok = await self.tap_keyboard_button(client, cur, bot_username, pick["btn"], kind)
                clicks += 1
                if not ok:
                    continue
                await asyncio.sleep(1.0)
                why = pick["why"]
                fresh = None
                try:
                    fresh = await client.get_messages(bot_username, cur.id)
                except Exception:
                    fresh = None
                if fresh is not None:
                    ftext = (getattr(fresh, "text", None) or getattr(fresh, "caption", None) or "")
                    if not keyboard_buttons(fresh)[0]:
                        return True, f"✅ {name} - تم التحقق ({why})"
                    if not is_emoji_captcha_text(ftext) and not custom_emoji_parts(fresh):
                        return True, f"✅ {name} - تم التحقق ({why})"
                    if is_emoji_captcha_text(ftext) and fresh.id == cur.id:
                        cur = fresh; continue
                nxt = await self._latest_bot_message(client, bot_username, after_id=cur.id)
                if nxt is None:
                    return True, f"✅ {name} - تم التحقق ({why})"
                ntext = (getattr(nxt, "text", None) or getattr(nxt, "caption", None) or "")
                if not is_emoji_captcha_text(ntext) and not custom_emoji_parts(nxt):
                    return True, f"✅ {name} - تم التحقق ({why})"
                cur = nxt
            return False, f"❌ {name} - فشل التحقق بعد {clicks} محاولات"
        except FloodWait as e:
            try: await asyncio.sleep(min(int(getattr(e, "value", 5) or 5), 15))
            except Exception: pass
            return False, f"❌ {name} - انتظار من تليجرام"
        except Exception as e:
            return False, f"❌ {name} - {str(e)}"

    async def _premium_emoji_trial(self, client, target_msg, bot_username, name=""):
        # متوافق مع الاستدعاءات القديمة — صار يستخدم الحل الدقيق بدل التخمين
        return await self.solve_emoji_captcha_precise(client, bot_username, target_msg, name)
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
                if elapsed < 1.0 and idx < len(accs):
                    await asyncio.sleep(1.0 - elapsed)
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
                if elapsed < 1.0 and idx < total:
                    await asyncio.sleep(1.0 - elapsed)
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
            await asyncio.sleep(1)
            msg = None
            for attempt in range(3):
                try:
                    msg = await client.get_messages(chat_id, msg_id)
                    if msg: break
                except: await asyncio.sleep(1)
            if not msg: return False, f"❌ {name} - لا يمكن قراءة الرسالة"
            here_url = None
            for ent in (msg.entities or msg.caption_entities or []):
                url = getattr(ent, 'url', None)
                if url and "t.me/" in url: here_url = url; break
            if not here_url and msg.reply_markup:
                for row in keyboard_rows(msg):
                    for btn in row:
                        if getattr(btn, "url", None) and "t.me/" in getattr(btn, "url", None): here_url = getattr(btn, "url", None); break
                    if here_url: break
            if not here_url:
                text = msg.text or msg.caption or ""
                url_match = re.search(r'https?://t\.me/[^\s]+', text)
                if url_match: here_url = url_match.group(0)
            if here_url: await self._follow_and_handle_conditions(client, here_url, name)
            await asyncio.sleep(3)
            try:
                msg_fresh = await client.get_messages(chat_id, msg_id)
                if msg_fresh and msg_fresh.reply_markup:
                    for row in keyboard_rows(msg_fresh):
                        for btn in row:
                            txt = (btn.text or "").strip()
                            if any(k in txt for k in ["المشاركة", "شارك", "سحب", "اشترك"]):
                                try:
                                    if getattr(btn, "callback_data", None):
                                        await client.request_callback_answer(chat_id, msg_id, getattr(btn, "callback_data", None))
                                    elif getattr(btn, "url", None):
                                        await self._follow_and_handle_conditions(client, getattr(btn, "url", None), name)
                                    await asyncio.sleep(1)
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
                await asyncio.sleep(3)
                await self._process_bot_flow(client, bot_username.strip(), name, send_time, max_rounds=8)
                return
            elif clean.count("/") >= 1:
                parts = clean.split("/")
                if parts[0] == "c" and len(parts) >= 3:
                    inner_chat = int("-100" + parts[1]); inner_id = int(parts[2])
                else:
                    inner_chat = parts[0]; inner_id = int(parts[1])
                if not str(inner_chat).startswith("-100"):
                    try: await client.join_chat(f"@{inner_chat}"); await asyncio.sleep(1.5)
                    except: pass
                try:
                    inner_msg = await client.get_messages(inner_chat, inner_id)
                    if inner_msg and inner_msg.reply_markup:
                        for row in keyboard_rows(inner_msg):
                            for btn in row:
                                if getattr(btn, "url", None) and "t.me/" in getattr(btn, "url", None):
                                    await self._follow_and_handle_conditions(client, getattr(btn, "url", None), name); return
                                elif getattr(btn, "callback_data", None):
                                    try:
                                        await client.request_callback_answer(inner_chat, inner_id, getattr(btn, "callback_data", None))
                                        await asyncio.sleep(1)
                                    except: pass
                                    return
                except: pass
        except: pass
    async def _process_bot_flow(self, client, bot_username, name="", send_time=None, max_rounds=8):
        if send_time is None: send_time = time.time()
        for round_num in range(max_rounds):
            target_msg = None
            try:
                async for m in client.get_chat_history(bot_username, limit=8):
                    if m.date and m.date.timestamp() < send_time - 10: continue
                    if m.reply_markup: target_msg = m; break
            except: pass
            if not target_msg: break
            text = target_msg.text or target_msg.caption or ""
            buttons = keyboard_rows(target_msg)
            is_join_request = any(k in text for k in ["انضم", "اشترك", "قناة", "قناه", "تفضل بالانضمام", "يجب الانضمام", "شترك بالقناه", "عليك الانضمام", "الاشتراك", "للاشتراك", "كون مشترك"])
            if is_join_request:
                channels = re.findall(r'@([A-Za-z0-9_]{4,})', text)
                links = re.findall(r't\.me/([A-Za-z0-9_]+)', text)
                all_channels = list(set(channels + links))
                skip = ["joinchat", "addstickers", "share", "c", "s", "iv", "proxy"]
                all_channels = [c for c in all_channels if c.lower() not in skip]
                joined_any = False
                for ch in all_channels:
                    try: await client.join_chat(f"@{ch}"); joined_any = True; await asyncio.sleep(1.2)
                    except UserAlreadyParticipant: joined_any = True
                    except FloodWait: await asyncio.sleep(2)
                    except: pass
                await asyncio.sleep(0.5)
                verify_clicked = False
                for row in buttons:
                    for btn in row:
                        btn_text = (btn.text or "").strip()
                        if any(k in btn_text for k in ["تحقق", "تأكيد", "انضممت", "تم", "متابعة", "متابعه", "التحقق"]):
                            try:
                                if getattr(btn, "callback_data", None):
                                    await client.request_callback_answer(bot_username, target_msg.id, getattr(btn, "callback_data", None))
                                elif getattr(btn, "url", None):
                                    await self._follow_and_handle_conditions(client, getattr(btn, "url", None), name)
                                await asyncio.sleep(2); verify_clicked = True; send_time = time.time()
                            except: pass
                            break
                    if verify_clicked: break
                if joined_any:
                    await asyncio.sleep(2); send_time = time.time(); continue
                else: break
            result = solve_math_captcha(text)
            if result is not None:
                if await self.click_button_by_text(client, target_msg, bot_username, str(result)):
                    await asyncio.sleep(2); send_time = time.time(); continue
            tgt = extract_target_emoji(text)
            if tgt:
                btn = find_emoji_button(buttons, tgt)
                if btn:
                    if await self.click_button_obj(client, target_msg, bot_username, btn):
                        await asyncio.sleep(2); send_time = time.time(); continue
            if buttons and (is_emoji_captcha_text(text) or custom_emoji_parts(target_msg)):
                ok_t, _d = await self.solve_emoji_captcha_precise(client, bot_username, target_msg, name)
                if not ok_t:
                    await rescue_captcha_with_owner(
                        bot_client(), client, target_msg, bot_username,
                        name=name, cache_key=bot_username, reason=_d
                    )
                await asyncio.sleep(2); send_time = time.time(); continue
            code = solve_captcha_numbers(text)
            if code:
                if await self.click_button_by_text(client, target_msg, bot_username, code):
                    await asyncio.sleep(2); send_time = time.time(); continue
            success_btn = False
            for row in buttons:
                for btn in row:
                    btn_text = (btn.text or "").strip()
                    if any(k in btn_text for k in ["المشاركة", "اشترك", "شارك", "سجل", "تسجيل"]):
                        try:
                            if getattr(btn, "callback_data", None):
                                await client.request_callback_answer(bot_username, target_msg.id, getattr(btn, "callback_data", None))
                            elif getattr(btn, "url", None):
                                await self._follow_and_handle_conditions(client, getattr(btn, "url", None), name)
                            await asyncio.sleep(1.5); send_time = time.time(); success_btn = True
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
                if elapsed < 1.0 and idx < total:
                    await asyncio.sleep(1.0 - elapsed)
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
                bot_username, param = link.split("?",1)
                bot_username = bot_username.strip()
                start_param = param.replace("start=","").strip()
                await client.send_message(bot_username, f"/start {start_param}")
            else:
                bot_username = link.strip(); start_param = ""
                await client.send_message(bot_username, "/start")

            # كابتشا؟ نحلها، وإذا ما عرفناها تروح للمالكين
            cap = None
            try:
                await asyncio.sleep(0.8)
                async for msg in client.get_chat_history(bot_username, limit=3):
                    if getattr(msg, "reply_markup", None) is None: continue
                    t = (msg.text or msg.caption or "")
                    if not keyboard_buttons(msg)[0]: continue
                    if (is_emoji_captcha_text(t) or custom_emoji_parts(msg)
                            or solve_math_captcha(t) is not None
                            or getattr(msg, "photo", None) is not None):
                        cap = msg; break
            except Exception:
                cap = None

            if cap is not None:
                ok, desc = await self.solve_emoji_captcha_precise(client, bot_username, cap, name)
                if ok: return True, f"✅ {name} - كابتشا محلولة"
                ok2, desc2, _saved = await rescue_captcha_with_owner(
                    bot_client(), client, cap, bot_username,
                    name=name, cache_key=bot_link, reason=desc
                )
                return ok2, desc2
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
                if elapsed < 1.0 and idx < len(accs):
                    await asyncio.sleep(1.0 - elapsed)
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
                await asyncio.sleep(0.5)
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
                if elapsed < 1.0 and idx < total:
                    await asyncio.sleep(1.0 - elapsed)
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
                await asyncio.sleep(0.5)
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
                if elapsed < 1.0 and idx < total:
                    await asyncio.sleep(1.0 - elapsed)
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
    async def check_spam(self, bot_client, msg):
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
        await msg.edit_text(f"🔍 ✅ {ok_count} | ⚠️ {banned_count}", reply_markup=menu(OWNER_ID))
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
# ═══════════════════════════════════════════════════════════════
# 📥 محرك استيراد الجلسات المتوازي
#    • حتى 50 جلسة بنفس اللحظة (لا أكثر) والباقي بالطابور
#    • وضعان: 🚀 فائق (بدون حد) / ⚡ 16 جلسة بالثانية
# ═══════════════════════════════════════════════════════════════
IMPORT_WORK_DIR = os.path.join(TEMP, "session_import")
os.makedirs(IMPORT_WORK_DIR, exist_ok=True)

# تنظيف أي بقايا من تشغيل سابق (المهام ما تتخزن)
try:
    for _p in glob.glob(os.path.join(IMPORT_WORK_DIR, "*")):
        try:
            shutil.rmtree(_p, ignore_errors=True) if os.path.isdir(_p) else os.remove(_p)
        except Exception:
            pass
except Exception:
    pass

IMPORT_MAX_PARALLEL = 50        # أقصى توازي مسموح
IMPORT_RATE_FAST = 0            # 0 = بدون حد (وضع فائق)
IMPORT_RATE_16 = 16             # 16 جلسة بالثانية
IMPORT_TRIES = 3                # محاولات لكل جلسة
IMPORT_AUTOSTART_DELAY = 4.0    # يبدأ تلقائياً بعد 4 ثواني من آخر ملف


def imp_mode_label(mode):
    return "🚀 فائق — 50 بالتوازي" if mode == "fast" else "⚡ 16 جلسة/ثانية"


def imp_fmt_time(sec):
    sec = int(max(0, sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


class _RateLimiter:
    """بوابة بدايات بمعدل محدد بالثانية (مثلاً 16/ث)"""

    def __init__(self, per_second):
        self.interval = (1.0 / per_second) if per_second else 0.0
        self._lock = None
        self._next = 0.0

    @property
    def lock(self):
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    async def acquire(self):
        if not self.interval:
            return
        async with self.lock:
            now = time.monotonic()
            slot = now if now > self._next else self._next
            self._next = slot + self.interval
            delay = slot - now
        if delay > 0:
            await asyncio.sleep(delay)


def _safe_extract_zip(zpath, target):
    out = []
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            name = info.filename
            if not name or name.endswith("/"):
                continue
            norm = os.path.normpath(name)
            if norm.startswith("..") or os.path.isabs(norm):
                continue
            dest = os.path.join(target, norm)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
            out.append(dest)
    return out


def _looks_like_session_string(s):
    if not s or len(s) < 100:
        return False
    if not re.fullmatch(r"[A-Za-z0-9_\-+/=]+", s):
        return False
    try:
        raw = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    except Exception:
        return False
    return len(raw) > 200


def _is_encrypted_session(s):
    """هل النص مشفّر بمفتاح البوت (ناتج enc)؟"""
    try:
        plain = dec(s)
    except Exception:
        return False
    return plain != s and _looks_like_session_string(plain)


class SessionImporter:
    """يستورد جلسات .session / zip / json / txt بتوازي قابل للضبط"""

    def __init__(self):
        self.jobs = {}

    # ─────────── إدارة المهمة ───────────
    def get_job(self, uid):
        return self.jobs.get(uid)

    def new_job(self, uid, mode="fast"):
        self.drop_job(uid)
        wdir = os.path.join(IMPORT_WORK_DIR, f"u{uid}_{int(time.time())}")
        os.makedirs(wdir, exist_ok=True)
        job = {
            "uid": uid, "mode": mode, "dir": wdir,
            "files": [], "items": [], "running": False, "cancelled": False,
            "task": None, "auto": None, "msg": None, "stats": None,
            "started": 0.0, "last_ui": 0.0,
        }
        self.jobs[uid] = job
        return job

    def drop_job(self, uid, remove_files=True):
        job = self.jobs.pop(uid, None)
        if not job:
            return
        for t in (job.get("task"), job.get("auto")):
            if t and not t.done():
                t.cancel()
        if remove_files:
            shutil.rmtree(job["dir"], ignore_errors=True)

    # ─────────── تفكيك الملفات إلى مهام ───────────
    def add_file(self, uid, path):
        job = self.get_job(uid) or self.new_job(uid)
        job["files"].append(path)
        return job

    def build_items(self, job):
        items = []
        for i, p in enumerate(job["files"]):
            items.extend(self._items_from_path(job, p, depth=0, tag=f"f{i}"))
        job["items"] = items
        return items

    def _items_from_path(self, job, path, depth=0, tag=""):
        items = []
        if depth > 3 or not os.path.isfile(path):
            return items
        name = os.path.basename(path)
        low = name.lower()
        if low.endswith("-journal"):
            return items
        if zipfile.is_zipfile(path):
            tgt = os.path.join(job["dir"], f"un{tag}{depth}{random.randint(100, 999)}")
            os.makedirs(tgt, exist_ok=True)
            try:
                extracted = _safe_extract_zip(path, tgt)
            except Exception as e:
                return [{"kind": "bad", "label": name, "error": f"zip تالف: {str(e)[:40]}"}]
            for f in sorted(extracted):
                items.extend(self._items_from_path(job, f, depth + 1, tag))
            return items
        if low.endswith(".session"):
            return [{"kind": "file", "path": path, "label": name}]
        if low.endswith(".json"):
            return self._items_from_json(path, name)
        if low.endswith((".txt", ".text", ".csv")):
            return self._items_from_txt(path, name)
        # نوع غير معروف → نحاول تحسس المحتوى
        try:
            with open(path, "rb") as f:
                head_b = f.read(16)
            if head_b.startswith(b"SQLite format 3"):
                return [{"kind": "file", "path": path, "label": name}]
        except Exception:
            pass
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                head = f.read(4096)
        except Exception:
            return [{"kind": "bad", "label": name, "error": "نوع ملف غير مدعوم"}]
        s = head.strip()
        if s.startswith("{") or s.startswith("["):
            return self._items_from_json(path, name)
        first = [l.strip() for l in s.splitlines() if l.strip()]
        if first and _looks_like_session_string(first[0].strip("\"' ")):
            return self._items_from_txt(path, name)
        return [{"kind": "bad", "label": name, "error": "نوع ملف غير مدعوم"}]

    def _items_from_json(self, path, label):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            return [{"kind": "bad", "label": label, "error": f"JSON تالف: {str(e)[:40]}"}]
        if isinstance(data, dict):
            picked = None
            for key in ("sessions", "accounts", "data", "items", "result"):
                if isinstance(data.get(key), list):
                    picked = data[key]
                    break
            data = picked if picked is not None else [data]
        if not isinstance(data, list):
            return [{"kind": "bad", "label": label, "error": "صيغة JSON غير معروفة"}]
        items = []
        for i, row in enumerate(data):
            tag = f"{label}#{i + 1}"
            if isinstance(row, str):
                items.append(self._string_item(row, tag))
            elif isinstance(row, dict):
                ss = row.get("session_string") or row.get("session") or row.get("string")
                if not ss:
                    items.append({"kind": "bad", "label": tag, "error": "بدون session_string"})
                    continue
                hint = row.get("first_name") or row.get("phone") or ""
                items.append(self._string_item(ss, tag, hint))
        return items

    def _items_from_txt(self, path, label):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.read().splitlines()
        except Exception as e:
            return [{"kind": "bad", "label": label, "error": str(e)[:40]}]
        items = []
        n = 0
        for line in lines:
            s = line.strip().strip("\"'").strip()
            if not s or s.startswith("#") or s.startswith("//"):
                continue
            n += 1
            items.append(self._string_item(s, f"{label}#{n}"))
        if n == 0:
            return [{"kind": "bad", "label": label, "error": "ما بيها نصوص جلسات"}]
        return items

    def _string_item(self, s, label, hint=""):
        s = (s or "").strip()
        if not _looks_like_session_string(s):
            return {"kind": "bad", "label": label, "error": "نص جلسة غير صالح"}
        stored = s if _is_encrypted_session(s) else enc(s)
        return {"kind": "string", "value": stored, "label": label, "hint": hint}

    # ─────────── التشغيل ───────────
    async def run(self, job, progress=None):
        job["started"] = time.time()
        job["last_ui"] = 0.0
        stats = {"ok": 0, "dup": 0, "fail": 0, "done": 0, "total": 0, "errors": {}}
        job["stats"] = stats
        try:
            items = self.build_items(job)
            stats["total"] = len(items)
            if not items:
                return stats
            rate = IMPORT_RATE_FAST if job["mode"] == "fast" else IMPORT_RATE_16
            limiter = _RateLimiter(rate)
            workers_count = max(1, min(IMPORT_MAX_PARALLEL, len(items)))
            sem = asyncio.Semaphore(workers_count)
            cursor = {"i": 0}
            lock = asyncio.Lock()

            async def worker():
                while True:
                    if job["cancelled"]:
                        return
                    async with lock:
                        idx = cursor["i"]
                        cursor["i"] += 1
                    if idx >= len(items):
                        return
                    await limiter.acquire()
                    async with sem:
                        res = await self._import_item(job, items[idx], idx)
                    stats["done"] += 1
                    st = res.get("status")
                    if st == "ok":
                        stats["ok"] += 1
                    elif st == "dup":
                        stats["dup"] += 1
                    else:
                        stats["fail"] += 1
                        reason = (res.get("reason") or "خطأ")[:70]
                        stats["errors"][reason] = stats["errors"].get(reason, 0) + 1
                    if progress:
                        try:
                            await progress(stats)
                        except Exception:
                            pass

            tasks = [asyncio.create_task(worker()) for _ in range(workers_count)]
            job["task"] = asyncio.gather(*tasks, return_exceptions=True)
            await job["task"]
            return stats
        finally:
            job["running"] = False

    async def _import_item(self, job, item, idx):
        if item.get("kind") == "bad":
            return {"status": "fail", "reason": item.get("error", "ملف غير مدعوم")}
        last = {"status": "fail", "reason": "خطأ غير معروف"}
        for attempt in range(IMPORT_TRIES):
            if job["cancelled"]:
                return {"status": "fail", "reason": "ملغى"}
            try:
                res = await self._import_once(job, item, idx)
            except Exception as e:
                res = {"status": "fail", "reason": self._err(e)}
            if res.get("status") != "fail":
                return res
            last = res
            reason = res.get("reason", "")
            if reason.startswith("FloodWait"):
                wait = 5
                m = re.search(r"FloodWait (\d+)", reason)
                if m:
                    wait = int(m.group(1))
                await asyncio.sleep(min(wait, 30))
                continue
            if any(k in reason for k in ("محذوف", "ملغاة", "مسحوبة", "محظور", "منتهية", "مستخدمة بمكانين")):
                return res
            await asyncio.sleep(1.5 * (attempt + 1))
        return last

    async def _import_once(self, job, item, idx):
        kind = item.get("kind")
        if kind == "bad":
            return {"status": "fail", "reason": item.get("error", "ملف غير مدعوم")}
        if kind == "string":
            return await self._from_string(item, idx)
        if kind == "file":
            return await self._from_file(job, item, idx)
        return {"status": "fail", "reason": "نوع غير مدعوم"}

    async def _from_string(self, item, idx):
        stored = item["value"]
        plain = dec(stored) if _is_encrypted_session(stored) else stored
        client = None
        try:
            client = Client(
                f"imp_str_{idx}", api_id=API_ID, api_hash=API_HASH,
                session_string=plain, in_memory=True, no_updates=True,
                device_model="Zaka", system_version="1.0", app_version="1.0"
            )
            await client.start()
            me = await client.get_me()
            return self._save(me, plain, item.get("hint") or item.get("label"))
        finally:
            if client:
                try:
                    await client.stop()
                except Exception:
                    pass

    async def _from_file(self, job, item, idx):
        run_dir = os.path.join(job["dir"], "run")
        os.makedirs(run_dir, exist_ok=True)
        name = f"s{idx}_{random.randint(1000, 9999)}"
        dst = os.path.join(run_dir, name + ".session")
        shutil.copy2(item["path"], dst)
        client = None
        try:
            client = Client(
                name, api_id=API_ID, api_hash=API_HASH, workdir=run_dir, no_updates=True,
                device_model="Zaka", system_version="1.0", app_version="1.0"
            )
            await client.start()
            me = await client.get_me()
            ss = await client.export_session_string()
            return self._save(me, ss, item.get("label"))
        finally:
            if client:
                try:
                    await client.stop()
                except Exception:
                    pass
            for p in (dst, dst + "-journal"):
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass

    def _save(self, me, session_string, hint=""):
        acc_uid = me.id
        if db.get_by_uid(acc_uid):
            return {"status": "dup", "reason": "موجود مسبقاً"}
        first = getattr(me, "first_name", None) or hint or str(acc_uid)
        db.add_acc(
            getattr(me, "phone_number", "") or "",
            getattr(me, "username", "") or "",
            first, acc_uid, enc(session_string), ""
        )
        return {"status": "ok", "reason": first}

    @staticmethod
    def _err(e):
        name = type(e).__name__
        if isinstance(e, FloodWait):
            return f"FloodWait {getattr(e, 'value', 0)}"
        mapping = {
            "UserDeactivated": "حساب محذوف/معطل",
            "UserDeactivatedBan": "حساب محظور",
            "AuthKeyUnregistered": "الجلسة ملغاة",
            "AuthKeyDuplicated": "الجلسة مستخدمة بمكانين",
            "AuthKeyInvalid": "مفتاح جلسة غير صالح",
            "SessionRevoked": "الجلسة مسحوبة",
            "SessionExpired": "الجلسة منتهية",
            "UserAlreadyParticipant": "موجود مسبقاً",
            "ApiIdInvalid": "API_ID/HASH غير صحيح",
            "Unauthorized": "جلسة غير صالحة",
            "OperationalError": "ملف جلسة بصيغة مختلفة (مو Pyrogram)",
            "DatabaseError": "ملف جلسة تالف",
            "ValueError": "جلسة غير صالحة",
        }
        return mapping.get(name, f"{name}: {str(e)[:50]}")


importer = SessionImporter()


def imp_mode_menu():
    return InlineKeyboardMarkup([
        [KbBtn("🚀 فائق السرعة — 50 بالتوازي", callback_data="impmode_fast", style="success")],
        [KbBtn("⚡ 16 جلسة بالثانية", callback_data="impmode_16", style="primary")],
        [KbBtn("🔙 رجوع", callback_data="menu_acc", style="primary")],
    ])


def imp_running_menu():
    return InlineKeyboardMarkup([[KbBtn("⏹ إلغاء الاستيراد", callback_data="impstop", style="danger")]])


def imp_collect_menu(count):
    return InlineKeyboardMarkup([
        [KbBtn(f"▶️ ابدأ الآن ({count})", callback_data="impgo", style="success")],
        [KbBtn("⏹ إغلاق", callback_data="impclose", style="danger")],
    ])


def imp_collect_text(job):
    return (
        f"📥 **استيراد الجلسات**\n{imp_mode_label(job['mode'])}\n\n"
        f"أرسل ملفات الجلسات (تكدر ترسل أكثر من ملف، تتراكم):\n"
        f"• `.session`\n"
        f"• `.zip` (بيه جلسات أو مجلدات)\n"
        f"• `.json` (نفس صيغة التصدير)\n"
        f"• `.txt` (سطر لكل جلسة)\n\n"
        f"📦 الملفات المستلمة: `{len(job['files'])}`\n"
        f"⏳ يبدأ تلقائياً بعد {int(IMPORT_AUTOSTART_DELAY)} ثواني من آخر ملف"
    )


async def imp_autostart(uid):
    try:
        await asyncio.sleep(IMPORT_AUTOSTART_DELAY)
    except asyncio.CancelledError:
        return
    job = importer.get_job(uid)
    if not job or job.get("running") or not job.get("files"):
        return
    asyncio.create_task(imp_start(uid))


async def imp_start(uid):
    job = importer.get_job(uid)
    if not job or job.get("running"):
        return
    msg = job.get("msg")
    if not job.get("files"):
        if msg:
            try:
                await msg.edit_text("❌ ما وصلني أي ملف — أرسل ملف جلسات أولاً",
                                    reply_markup=imp_collect_menu(0))
            except Exception:
                pass
        return
    job["running"] = True
    job["cancelled"] = False
    states.pop(uid, None)
    auto = job.get("auto")
    if auto and not auto.done():
        auto.cancel()

    if msg:
        try:
            await msg.edit_text(f"⏳ **جاري قراءة الملفات...**\n{imp_mode_label(job['mode'])}",
                                reply_markup=imp_running_menu())
        except Exception:
            pass

    async def progress(stats):
        now = time.time()
        if now - job.get("last_ui", 0) < 1.5:
            return
        job["last_ui"] = now
        elapsed = now - job.get("started", now)
        rate = (stats["done"] / elapsed) if elapsed > 0.5 else 0
        left = max(0, stats["total"] - stats["done"])
        if not msg:
            return
        try:
            await msg.edit_text(
                f"📥 **الاستيراد شغّال**\n"
                f"{imp_mode_label(job['mode'])}\n\n"
                f"🧩 المهام: `{stats['total']}` | ⏳ بالطابور: `{left}`\n"
                f"✅ نجح: `{stats['ok']}` | ⏭ مكرر: `{stats['dup']}` | ❌ فشل: `{stats['fail']}`\n"
                f"📈 السرعة: `{rate:.1f}`/ثانية | ⏱ `{imp_fmt_time(elapsed)}`",
                reply_markup=imp_running_menu()
            )
        except Exception:
            pass

    try:
        stats = await importer.run(job, progress)
    except Exception as e:
        stats = job.get("stats") or {"ok": 0, "dup": 0, "fail": 0, "done": 0, "total": 0, "errors": {}}
        stats["errors"][SessionImporter._err(e)] = stats["errors"].get(SessionImporter._err(e), 0) + 1

    elapsed = time.time() - job.get("started", time.time())
    done = stats.get("done", 0)
    rate = (done / elapsed) if elapsed > 0.5 else 0
    head = "⏹ **توقف الاستيراد**" if job.get("cancelled") else "✅ **خلص الاستيراد**"
    text = (
        f"{head}\n\n{imp_mode_label(job['mode'])}\n\n"
        f"🧩 المهام: `{stats.get('total', 0)}`\n"
        f"✅ نجح: `{stats.get('ok', 0)}`\n"
        f"⏭ مكرر (موجود مسبقاً): `{stats.get('dup', 0)}`\n"
        f"❌ فشل: `{stats.get('fail', 0)}`\n"
        f"⏱ الوقت: `{imp_fmt_time(elapsed)}` — `{rate:.1f}`/ثانية\n"
        f"📊 إجمالي حسابات البوت: `{db.count()}`"
    )
    top = sorted((stats.get("errors") or {}).items(), key=lambda kv: -kv[1])[:3]
    if top:
        text += "\n\n**أسباب الفشل:**\n" + "\n".join(f"• {r} × {n}" for r, n in top)
    text += "\n\nالحسابات الجديدة تنشغل تلقائياً عند أول استخدام."
    if msg:
        try:
            await msg.edit_text(text, reply_markup=menu_acc())
        except Exception:
            pass
    try:
        name, username = await get_user_info(uid)
        await send_log(
            f"📥 **استيراد جلسات**\n👤 {name} | {username}\n"
            f"{imp_mode_label(job['mode'])}\n"
            f"✅ {stats.get('ok', 0)} | ⏭ {stats.get('dup', 0)} | ❌ {stats.get('fail', 0)}"
        )
    except Exception:
        pass
    importer.drop_job(uid)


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
        [KbBtn("📥 استيراد JSON", callback_data="import_s", style="success"), KbBtn("📤 تصدير JSON", callback_data="export_json", style="primary")],
        [KbBtn("⚡ استيراد جلسات متوازي (50)", callback_data="impmenu", style="success")],
        [KbBtn("🔙 رجوع", callback_data="main", style="primary")],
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
        f"👑 <b>المالك:</b> <code>{owners_text()}</code>\n"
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
    await am.check_spam(c, msg)

async def cb_handler(c, cb):
    uid = cb.from_user.id
    if not db.is_admin(uid): return await cb.answer("⛔ غير مصرح", show_alert=True)
    d = cb.data; mu = menu(uid)

    if d == "cancel_op": cancel_flags[uid] = True; await cb.answer("⏹"); return

    # ═══ جواب كابتشا الإنقاذ (من المالكين) ═══
    if d.startswith("capck_"):
        parts = d.split("_")
        if len(parts) < 3: return await cb.answer("⚠️", show_alert=True)
        token, what = parts[1], parts[2]
        entry = captcha_queue.get(token)
        if not entry:
            return await cb.answer("⌛ خلصت — الحساب تحرك", show_alert=True)
        if entry.get("result") is not None:
            return await cb.answer("✅ انحلت من قبل", show_alert=True)
        if what == "skip":
            entry["result"] = "skip"
            return await cb.answer("⏭ تخطي")
        try: idx = int(what)
        except Exception: return await cb.answer("⚠️", show_alert=True)
        ch = entry.get("choices") or []
        if not (0 <= idx < len(ch)):
            return await cb.answer("⚠️ خيار غير موجود", show_alert=True)
        entry["result"] = {"choice": ch[idx]}
        await cb.answer("✅ تم — جاري التطبيق")
        try: await cb.message.edit_reply_markup(reply_markup=None)
        except Exception: pass
        return

    # ═══ اختيار إجابة كابتشا يدوي ═══
    if d.startswith("capans_"):
        clicked_msg_id = cb.message.id
        if clicked_msg_id in pending_captchas:
            pending_captchas[clicked_msg_id]["result"] = d
            await cb.answer("✅ تم الاختيار")
            print(f"[DEBUG] كابتشا {clicked_msg_id}: اخترت {d}")
        else:
            await cb.answer("⚠️ خلصت", show_alert=True)
        return

    if d == "main": await cb.message.edit_text("📋:", reply_markup=mu)
    elif d == "noop": await cb.answer("📋", show_alert=True)
    elif d == "menu_acc": await cb.message.edit_text("👤 **الحسابات**\n\nاختر:", reply_markup=menu_acc())

    # ═══ استيراد جلسات متوازي ═══
    elif d == "impmenu":
        await cb.answer()
        await cb.message.edit_text(
            "📥 **استيراد الجلسات — اختر السرعة**\n\n"
            "🚀 **فائق**: 50 جلسة بنفس اللحظة، أقصى سرعة\n"
            "⚡ **16/ثانية**: 16 جلسة بالثانية، أهدأ على الحسابات\n\n"
            "بالوضعين: الباقي ينتظر بالطابور ويدخل تلقائياً.",
            reply_markup=imp_mode_menu()
        )
    elif d in ("impmode_fast", "impmode_16"):
        mode = "fast" if d == "impmode_fast" else "r16"
        job = importer.new_job(uid, mode)
        job["msg"] = cb.message
        states[uid] = "import_collect"
        await cb.answer(f"✅ {imp_mode_label(mode)}")
        await cb.message.edit_text(imp_collect_text(job), reply_markup=imp_collect_menu(0))
    elif d == "impgo":
        await cb.answer("🚀")
        asyncio.create_task(imp_start(uid))
    elif d == "impstop":
        job = importer.get_job(uid)
        if job:
            job["cancelled"] = True
        await cb.answer("⏹ جاري الإيقاف")
    elif d == "impclose":
        job = importer.get_job(uid)
        if job:
            job["cancelled"] = True
        importer.drop_job(uid)
        states.pop(uid, None)
        await cb.answer("⏹")
        await cb.message.edit_text("👤 **الحسابات**\n\nاختر:", reply_markup=menu_acc())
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
        if not acc: return await cb.answer("❌ غير موجود", show_alert=True)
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
        if not acc: return await cb.answer("❌", show_alert=True)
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
        elif nxt == "ref":
            await cb.message.edit_text("⚡ **الوضع الفائق (16/ثانية) مُفعّل**\n\n🚀 جاري...")
            await run_ref(uid, cb.message, 0)
        else:
            await cb.message.edit_text("❌ خطأ: لا يوجد عملية محددة")

    # ═══ اللوق ═══
    elif d == "log_menu":
        if not is_owner(uid): return await cb.answer("🔒", show_alert=True)
        await cb.message.edit_text("📢 **إعدادات اللوق**\n\nلربط: أرسل `/setlog` في القروب", reply_markup=log_menu())
    elif d == "log_test":
        if not is_owner(uid): return await cb.answer("🔒", show_alert=True)
        name, username = await get_user_info(uid)
        await send_log(f"🧪 **تجربة اللوق**\n👤 {name} | {username}\n⏰ `{datetime.now().strftime('%H:%M:%S')}`")
        await cb.answer("✅ تم الإرسال", show_alert=True)
    elif d == "log_unlink":
        if not is_owner(uid): return await cb.answer("🔒", show_alert=True)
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
        if not acc: return await cb.answer("❌", show_alert=True)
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
        if not accs: return await cb.answer("❌", show_alert=True)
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
        if not acc: return await cb.answer("❌", show_alert=True)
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
    elif d == "export_json":
        msg = await cb.message.edit_text("⏳..."); ok, path, cnt = export_sessions_json()
        if ok: await cb.message.reply_document(path, caption=f"✅ {cnt}"); await msg.edit_text(f"✅ {cnt}", reply_markup=menu_acc())
    elif d == "spam_check":
        if db.count() == 0: return await cb.message.edit_text("❌", reply_markup=menu_tools())
        msg = await cb.message.edit_text("🛡 جاري فحص السبام...")
        await am.check_spam(c, msg)
    elif d == "admin_manage":
        if not is_owner(uid): return await cb.answer("🔒", show_alert=True)
        await cb.message.edit_text("👑 **إدارة المشرفين**", reply_markup=admin_manage_menu())
    elif d == "admin_add":
        if not is_owner(uid): return await cb.answer("🔒", show_alert=True)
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
        else: await cb.answer("❌", show_alert=True)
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

    # ═══ المالك يرسل جواب كابتشا كنص ═══
    if t and not t.startswith("/") and s is None:
        _tok = captcha_text_wait.get(uid)
        _entry = captcha_queue.get(_tok) if _tok else None
        if _entry is not None and _entry.get("result") is None:
            _entry["result"] = {"text": t}
            captcha_text_wait.pop(uid, None)
            return await m.reply("✅ استلمت الجواب — جاري تطبيقه")

    # ═══ استيراد الجلسات المتوازي: جمع الملفات ═══
    if s == "import_collect":
        job = importer.get_job(uid)
        if not job:
            states.pop(uid, None)
            return
        if m.document:
            idx = len(job["files"]) + 1
            safe = re.sub(r"[^\w.\-]", "_", m.document.file_name or f"file{idx}")
            dest = os.path.join(job["dir"], f"src{idx}_{safe}")
            try:
                await m.download(file_name=dest)
            except Exception as e:
                return await m.reply(f"❌ تعذر تحميل الملف: {str(e)[:60]}")
            job["files"].append(dest)
            try:
                await job["msg"].edit_text(imp_collect_text(job),
                                           reply_markup=imp_collect_menu(len(job["files"])))
            except Exception:
                pass
            auto = job.get("auto")
            if auto and not auto.done():
                auto.cancel()
            job["auto"] = asyncio.create_task(imp_autostart(uid))
            return
        low = (t or "").strip().lower()
        if low in ("ابدأ", "ابدا", "start", "go", "تم", "ok", "✅"):
            asyncio.create_task(imp_start(uid))
            return
        if low in ("إلغاء", "الغاء", "cancel", "stop", "⏹"):
            importer.drop_job(uid)
            states.pop(uid, None)
            return await m.reply("⏹ تم الإلغاء", reply_markup=menu_acc())
        return await m.reply("📥 أرسل ملف جلسات (‎.session / zip / json / txt) أو اضغط «ابدأ الآن»")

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
            states[uid] = "code"; await msg.edit_text("📨 أرسل الكود:")
        else: await msg.edit_text(f"❌ {result['err']}"); states.pop(uid, None)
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
        else: await msg.edit_text(f"❌ {result['err']}"); states.pop(uid, None); tmp.pop(uid, None)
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
        else: states[uid] = "vote_count"; await m.reply(f"🗳 كم حساب؟")
    elif s == "vote_count":
        total = db.count(); cnt = total if t in ["الكل", "all"] else (int(t) if t.isdigit() and int(t) <= total else total)
        tmp[uid]['vote_count'] = cnt
        tmp[uid]['next_after_mode'] = "vote"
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
    print(f"🤖 بوت رشق الإحالات | 👑 {owners_text()} | 📊 {db.count()}")
    print(f"🎨 ألوان الأزرار: {'✅' if _HAS_STYLE else '⚠️'}")
    loaded = await am.load_all()
    print(f"✅ {loaded} جلسة")
    app = Client("bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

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
    try:
        await send_log(f"🤖 **البوت اشتغل**\n👤 @{me.username}\n📊 {db.count()} حساب\n⏰ `{datetime.now().strftime('%H:%M:%S')}`")
    except: pass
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
