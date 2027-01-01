import os, sqlite3, hashlib, json
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (Message, CallbackQuery, WebAppInfo, BufferedInputFile,
    InlineKeyboardMarkup as KB, InlineKeyboardButton as Btn)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN = int(os.environ["ADMIN_ID"])
URL = os.environ["WEBAPP_URL"]
CARD, OWNER, SUPPORT = "9860350168227964", "YAKHYOKHON KHAMIDJONOV", "xonmillioner"

bot, dp = Bot(TOKEN), Dispatcher()
db = sqlite3.connect(os.getenv("DB_PATH", "shop.db"), isolation_level=None)
db.row_factory = sqlite3.Row
db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, bal INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS topups(id INTEGER PRIMARY KEY, uid INTEGER, sum INTEGER,
  status TEXT DEFAULT 'new', hash TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, uid INTEGER, name TEXT,
  price INTEGER, pubg TEXT, status TEXT DEFAULT 'wait');
""")

OLD = os.getenv("OLD_DATA", "/etc/secrets/data.json")
if os.path.exists(OLD):
    with open(OLD, encoding="utf-8") as f:
        for uid, bal in json.load(f).get("balances", {}).items():
            if uid.isdigit() and int(uid) > 0:
                db.execute("INSERT OR IGNORE INTO users(id,bal) VALUES(?,?)", (int(uid), int(bal)))

def user(uid):
    db.execute("INSERT OR IGNORE INTO users(id) VALUES(?)", (uid,))
    return db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

def buttons(kind, i):
    return KB(inline_keyboard=[[
        Btn(text="✅ Tasdiqlash", callback_data=f"{kind}:{i}:ok"),
        Btn(text="❌ Rad etish", callback_data=f"{kind}:{i}:no")]])

async def receipt(uid, tid, data, name):
    t = db.execute("SELECT * FROM topups WHERE id=? AND uid=? AND status='new'", (tid, uid)).fetchone()
    if not t:
        return "To'lov topilmadi yoki chek allaqachon yuborilgan."
    try:
        db.execute("UPDATE topups SET status='wait', hash=? WHERE id=?",
                   (hashlib.sha256(data).hexdigest(), tid))
    except sqlite3.IntegrityError:
        return "Bu chek avval yuborilgan."
    try:
        chat = await bot.get_chat(uid)
        who = f"@{chat.username} ({uid})" if chat.username else str(uid)
        kw = dict(caption=f"💳 Yangi chek (KHAMIDOV UC)\nUser: {who}\nSumma: {t['sum']} so'm\nID: {tid}",
                  reply_markup=buttons("t", tid))
        file = BufferedInputFile(data, name)
        if name.lower().endswith((".jpg", ".jpeg", ".png")):
            try:
                await bot.send_photo(ADMIN, file, **kw)
            except Exception:
                await bot.send_document(ADMIN, file, **kw)
        else:
            await bot.send_document(ADMIN, file, **kw)
    except Exception:
        db.execute("UPDATE topups SET status='new', hash=NULL WHERE id=?", (tid,))
        raise
    return "Chek yuborildi. Admin tekshirgach balansingizga qo'shiladi."

@dp.message(Command("start", "shop"))
async def start(m: Message):
    user(m.from_user.id)
    await m.answer(
        f"Assalomu aleykum, {m.from_user.first_name}! ❤️\n🎮 KHAMIDOV UC do'koniga xush kelibsiz!\n\n"
        f"PUBG Mobile UC'ni tez va xavfsiz sotib oling 💎\nYordam: @{SUPPORT}",
        reply_markup=KB(inline_keyboard=[[Btn(text="🚀 Do'konni ochish", web_app=WebAppInfo(url=URL))]]))

@dp.message(F.photo | F.document, F.chat.type == "private")
async def photo(m: Message):
    t = db.execute("SELECT id FROM topups WHERE uid=? AND status='new' ORDER BY id DESC",
                   (m.from_user.id,)).fetchone()
    if not t:
        return await m.answer("Avval do'konda to'lov summasini kiriting.")
    f = m.photo[-1] if m.photo else m.document
    if f.file_size > 10_000_000:
        return await m.answer("Fayl 10 MB dan kichik bo'lsin.")
    data = (await bot.download(f)).read()
    name = "chek.jpg" if m.photo else (m.document.file_name or "chek")
    await m.answer(await receipt(m.from_user.id, t["id"], data, name))

@dp.callback_query(F.from_user.id == ADMIN)
async def decide(c: CallbackQuery):
    kind, i, act = c.data.split(":")
    table = "topups" if kind == "t" else "orders"
    new = "done" if act == "ok" else "no"
    cur = db.execute(f"UPDATE {table} SET status=? WHERE id=? AND status='wait'", (new, i))
    if not cur.rowcount:
        return await c.answer("Allaqachon ko'rib chiqilgan")
    r = db.execute(f"SELECT * FROM {table} WHERE id=?", (i,)).fetchone()
    if kind == "t":
        if act == "ok":
            db.execute("UPDATE users SET bal=bal+? WHERE id=?", (r["sum"], r["uid"]))
        text = f"To'lov #{i}: " + ("balansga qo'shildi ✅" if act == "ok" else "rad etildi ❌")
    else:
        if act == "no":
            db.execute("UPDATE users SET bal=bal+? WHERE id=?", (r["price"], r["uid"]))
        text = f"Buyurtma #{i} ({r['name']}): " + ("bajarildi ✅" if act == "ok" else "bekor qilindi, pul qaytdi")
    await c.message.edit_reply_markup(reply_markup=None)
    await c.answer("Bajarildi")
    await bot.send_message(r["uid"], text)
