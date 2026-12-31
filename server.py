import json
import os
import threading
import time
from flask import Flask, jsonify, request
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
ADMIN_ID = int(os.environ["ADMIN_ID"])
WEBAPP_URL = "https://yaxyoxonhamidjonovvv-a11y.github.io/Khamidov-uc/"
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
BAL_FILE = "balances.json"

app = Flask(__name__)
state_lock = threading.Lock()


def load_bal():
    if not os.path.exists(BAL_FILE):
        return {}
    with open(BAL_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_bal(data):
    tmp = f"{BAL_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, BAL_FILE)


def tg_post(method, payload=None, files=None):
    try:
        return requests.post(
            f"{API}/{method}",
            data=None if files else None,
            json=None if files else payload,
            files=files,
            timeout=30,
        )
    except Exception as e:
        print(f"Telegram API error ({method}): {e}")
        return None


@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.get("/")
def health():
    return jsonify({"status": "ok", "service": "KHAMIDOV UC"})


@app.route("/api/deposit", methods=["POST", "OPTIONS"])
def deposit():
    if request.method == "OPTIONS":
        return ("", 204)

    photo = request.files.get("photo")
    try:
        amount = int(request.form.get("amount", "0"))
        user_id = int(request.form.get("user_id", "0"))
    except ValueError:
        return jsonify({"ok": False, "error": "Noto'g'ri format"}), 400

    username = (request.form.get("username") or "").strip()

    if not photo or amount < 10000:
        return jsonify({"ok": False, "error": "Rasm yoki summa noto'g'ri"}), 400

    kb = {
        "inline_keyboard": [[
            {"text": "✅ Tasdiqlash", "callback_data": f"ok:{user_id}:{amount}"},
            {"text": "❌ Rad etish", "callback_data": f"no:{user_id}:{amount}"},
        ]]
    }

    try:
        resp = requests.post(
            f"{API}/sendPhoto",
            data={
                "chat_id": ADMIN_ID,
                "caption": (
                    "💳 <b>Yangi chek (KHAMIDOV UC)</b>\n"
                    f"User: {username or 'noma’lum'} (<code>{user_id}</code>)\n"
                    f"Summa: <b>{amount:,} so'm</b>".replace(",", " "),
                ),
                "parse_mode": "HTML",
                "reply_markup": json.dumps(kb),
            },
            files={"photo": (photo.filename or "receipt.jpg", photo.stream, photo.mimetype or "image/jpeg")},
            timeout=30,
        )
        if not resp.ok:
            return jsonify({"ok": False, "error": "Telegramga yuborilmadi"}), 502
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    return jsonify({"ok": True})


@app.get("/api/balance")
def balance():
    uid = str(request.args.get("user_id", "0")).strip()
    with state_lock:
        bal = load_bal()
        value = int(bal.get(uid, 0))
    return jsonify({"balance": value})


@app.route("/api/order", methods=["POST", "OPTIONS"])
def order():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    uid = str(data.get("user_id", "0")).strip()
    username = str(data.get("username", "")).strip()
    item = str(data.get("item", "")).strip()
    pubg_id = str(data.get("pubg_id", "")).strip()

    try:
        price = int(data.get("price", 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Narx noto'g'ri"}), 400

    if not item or not pubg_id or price <= 0:
        return jsonify({"ok": False, "error": "Ma'lumotlar to'liq emas"}), 400

    with state_lock:
        bal = load_bal()
        current = int(bal.get(uid, 0))
        if uid != "0" and current < price:
            return jsonify({"ok": False, "error": "Balans yetarli emas", "balance": current}), 400

        if uid != "0":
            current -= price
            bal[uid] = current
            save_bal(bal)

    tg_post(
        "sendMessage",
        {
            "chat_id": ADMIN_ID,
            "text": (
                "🛒 <b>Yangi buyurtma (KHAMIDOV UC)</b>\n"
                f"User: {username or 'noma’lum'} (<code>{uid}</code>)\n"
                f"Paket: <b>{item}</b>\n"
                f"Narx: <b>{price:,} so'm</b>\n"
                f"PUBG ID: <code>{pubg_id}</code>".replace(",", " "),
            ),
            "parse_mode": "HTML",
        },
    )
    return jsonify({"ok": True, "balance": current})


@app.post("/webhook")
def webhook():
    upd = request.get_json(silent=True) or {}

    msg = upd.get("message")
    if msg:
        text = (msg.get("text") or "").strip()
        chat_id = msg["chat"]["id"]
        if text.startswith(("/start", "/shop")):
            kb = {
                "inline_keyboard": [[
                    {"text": "🚀 Do'konni ochish", "web_app": {"url": WEBAPP_URL}}
                ]]
            }
            tg_post(
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": (
                        "🎮 <b>KHAMIDOV UC</b>\n"
                        "PUBG Mobile Global UC do'koni 💎\n\n"
                        "👇 Do'konni ochish uchun tugmani bosing:"
                    ),
                    "parse_mode": "HTML",
                    "reply_markup": kb,
                },
            )
            return jsonify({"ok": True})

        if int(chat_id) == ADMIN_ID and text.startswith("/addbal "):
            parts = text.split()
            if len(parts) == 3:
                try:
                    target_uid = str(int(parts[1]))
                    add_amt = int(parts[2])
                    with state_lock:
                        bal = load_bal()
                        bal[target_uid] = int(bal.get(target_uid, 0)) + add_amt
                        new_bal = bal[target_uid]
                        save_bal(bal)
                    tg_post("sendMessage", {"chat_id": ADMIN_ID, "text": f"✅ {target_uid} balansi: {new_bal} so'm"})
                    tg_post("sendMessage", {"chat_id": int(target_uid), "text": f"✅ Hisobingiz {add_amt} so'mga to'ldirildi!"})
                except Exception:
                    tg_post("sendMessage", {"chat_id": ADMIN_ID, "text": "Format: /addbal USER_ID SUMMA"})
            return jsonify({"ok": True})

    cq = upd.get("callback_query")
    if cq:
        data = cq.get("data", "")
        parts = data.split(":")
        ans = "Xato"
        if len(parts) == 3:
            action, uid_str, amt_str = parts
            try:
                uid = int(uid_str)
                amt = int(amt_str)
            except ValueError:
                uid, amt = 0, 0

            if action == "ok" and uid != 0:
                with state_lock:
                    bal = load_bal()
                    bal[str(uid)] = int(bal.get(str(uid), 0)) + amt
                    new_bal = bal[str(uid)]
                    save_bal(bal)
                tg_post(
                    "sendMessage",
                    {
                        "chat_id": uid,
                        "text": f"✅ Hisobingiz {amt:,} so'mga to'ldirildi! Joriy balans: {new_bal:,} so'm".replace(",", " "),
                    },
                )
                ans = "Tasdiqlandi"
            elif action == "no" and uid != 0:
                tg_post(
                    "sendMessage",
                    {"chat_id": uid, "text": "❌ Chek rad etildi. Qayta tekshirib yuboring."},
                )
                ans = "Rad etildi"

        tg_post(
            "answerCallbackQuery",
            {"callback_query_id": cq["id"], "text": ans},
        )
        orig = cq.get("message") or {}
        if orig.get("chat") and orig.get("message_id"):
            old_cap = orig.get("caption") or ""
            status_txt = "\n\n✅ <b>TASDIQLANDI</b>" if ans == "Tasdiqlandi" else "\n\n❌ <b>RAD ETILDI</b>"
            tg_post(
                "editMessageCaption",
                {
                    "chat_id": orig["chat"]["id"],
                    "message_id": orig["message_id"],
                    "caption": old_cap + status_txt,
                    "parse_mode": "HTML",
                },
            )

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
