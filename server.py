import asyncio, hmac, hashlib, json, os, time
from urllib.parse import parse_qsl
from aiohttp import web
from aiogram.types import MenuButtonWebApp, WebAppInfo
from bot import *

UC = [(60,12000),(120,24000),(180,36000),(240,48000),(325,60000),(660,120000),
      (1800,300000),(3850,600000),(8100,1150000)]
PACKS = [("First Purchase Pack",12300),("Prime (1 oy)",12300),("Prime (6 oy)",73800),
 ("Prime (12 oy)",147600),("Prime Plus (1 oy)",122800),("Prime Plus (6 oy)",737100),
 ("Prime Plus (12 oy)",1474000),("Elite Pass LV1-50",72500),("Elite Pass LV1-100",144900),
 ("Elite Pass Plus LV1-100",362300),("Weekly Deal Pack 1",12100),("Weekly Deal Pack 2",36300),
 ("Weekly Mythic Emblem Value Pack",36300),("Mythic Emblem Pack",61400),
 ("Upgradable Firearm Materials Pack",36900)]
ITEMS = [{"name":f"{n} UC","price":p,"uc":True} for n,p in UC] + \
        [{"name":n,"price":p,"uc":False} for n,p in PACKS]

def auth(req):
    d = dict(parse_qsl(req.headers.get("X-Init-Data", "")))
    h = d.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(h, good) or time.time() - int(d.get("auth_date", 0)) > 86400:
        raise web.HTTPUnauthorized()
    uid = json.loads(d["user"])["id"]
    user(uid)
    return uid

async def index(req):
    page = open("index.html", encoding="utf-8").read()
    js = open("adapter.js", encoding="utf-8").read()
    head, tail = page.rsplit("</body>", 1)
    return web.Response(text=f"{head}<script>{js}</script></body>{tail}", content_type="text/html")

async def me(req):
    uid = auth(req)
    rows = lambda q: [dict(r) for r in db.execute(q, (uid,))]
    return web.json_response({"bal": user(uid)["bal"], "items": ITEMS, "support": SUPPORT,
        "orders": rows("SELECT id,name,price,status FROM orders WHERE uid=? ORDER BY id DESC LIMIT 10"),
        "topups": rows("SELECT id,sum,status FROM topups WHERE uid=? ORDER BY id DESC LIMIT 10")})

async def topup(req):
    uid = auth(req)
    s = int((await req.json())["sum"])
    if not 1000 <= s <= 10_000_000:
        return web.json_response({"msg": "Summa 1 000 – 10 000 000 so'm bo'lsin."})
    i = db.execute("INSERT INTO topups(uid,sum) VALUES(?,?)", (uid, s)).lastrowid
    return web.json_response({"id": i, "sum": s, "card": CARD, "owner": OWNER})

async def check(req):
    uid = auth(req)
    p = await req.post()
    f = p["file"]
    msg = await receipt(uid, int(p["id"]), f.file.read(), f.filename)
    return web.json_response({"msg": msg})

async def order(req):
    uid = auth(req)
    b = await req.json()
    n, pubg = int(b["item"]), str(b["pubg"]).strip()
    if not (0 <= n < len(ITEMS) and pubg.isdigit() and 5 <= len(pubg) <= 15):
        return web.json_response({"msg": "Paketni tanlang va PUBG ID'ni to'g'ri kiriting."})
    it = ITEMS[n]
    if not db.execute("UPDATE users SET bal=bal-? WHERE id=? AND bal>=?",
                      (it["price"], uid, it["price"])).rowcount:
        return web.json_response({"msg": "Balans yetarli emas."})
    i = db.execute("INSERT INTO orders(uid,name,price,pubg) VALUES(?,?,?,?)",
                   (uid, it["name"], it["price"], pubg)).lastrowid
    await bot.send_message(ADMIN, f"Buyurtma #{i}\n{it['name']}, {it['price']} so'm\nPUBG ID: {pubg}\n"
                           f"Foydalanuvchi: {uid}", reply_markup=buttons("o", i))
    return web.json_response({"msg": f"Buyurtma #{i} qabul qilindi."})

async def main():
    app = web.Application(client_max_size=10*1024**2)
    app.add_routes([web.get("/", index), web.get("/api/me", me), web.post("/api/topup", topup),
                    web.post("/api/check", check), web.post("/api/order", order)])
    run = web.AppRunner(app)
    await run.setup()
    await web.TCPSite(run, "0.0.0.0", int(os.getenv("PORT", 8080))).start()
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="💎 Khamidov UC", web_app=WebAppInfo(url=URL)))
    await bot.delete_webhook()
    await dp.start_polling(bot)

asyncio.run(main())
