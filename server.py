import json
import os
import uuid
from flask import Flask, jsonify, request, send_from_directory
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=BASE_DIR, static_url_path="")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8578660120").strip() or "8578660120")
DATA_FILE = os.environ.get("DATA_FILE", os.path.join(BASE_DIR, "data.json"))
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()


def tg_api(method: str, payload: dict | None = None, files: dict | None = None):
    if not BOT_TOKEN:
        return {"ok": False, "description": "BOT_TOKEN missing"}
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        if files:
            r = requests.post(url, data=payload or {}, files=files, timeout=25)
        else:
            r = requests.post(url, json=payload or {}, timeout=20)
        return r.json()
    except Exception as e:
        return {"ok": False, "description": str(e)}


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {"balances": {}, "pending_deposits": {}, "orders": []}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("balances", {})
        data.setdefault("pending_deposits", {})
        data.setdefault("orders", [])
        return data
    except Exception:
        return {"balances": {}, "pending_deposits": {}, "orders": []}


def save_data(data: dict) -> None:
    parent = os.path.dirname(DATA_FILE)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{DATA_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def get_balance(user_id: int | str) -> int:
    data = load_data()
    return int(data["balances"].get(str(user_id), 0))


def set_balance(user_id: int | str, amount: int) -> int:
    data = load_data()
    data["balances"][str(user_id)] = max(0, int(amount))
    save_data(data)
    return data["balances"][str(user_id)]


def fmt_sum(n: int) -> str:
    return f"{int(n):,}".replace(",", " ") + " so'm"


@app.after_request
def add_cors_headers(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.route("/", methods=["GET"])
def index():
    index_path = os.path.join(BASE_DIR, "index.html")
    if os.path.exists(index_path):
        return send_from_directory(BASE_DIR, "index.html")
    return jsonify({"ok": True, "service": "KHAMIDOV UC backend"})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "service": "KHAMIDOV UC backend"})


@app.route("/api/balance", methods=["GET", "OPTIONS"])
def api_balance():
    if request.method == "OPTIONS":
        return ("", 204)
    user_id = request.args.get("user_id", "0").strip()
    return jsonify({"ok": True, "balance": get_balance(user_id)})


@app.route("/api/deposit", methods=["POST", "OPTIONS"])
def api_deposit():
    if request.method == "OPTIONS":
        return ("", 204)

    user_id = str(request.form.get("user_id", "0")).strip()
    username = (request.form.get("username") or "").strip()
    amount_raw = request.form.get("amount", "0").strip()

    try:
        amount = int(float(amount_raw))
    except Exception:
        return jsonify({"ok": False, "error": "Noto'g'ri summa"}), 400

    if amount < 1000:
        return jsonify({"ok": False, "error": "Minimal summa 1 000 so'm"}), 400

    photo = request.files.get("photo")
    if not photo:
        return jsonify({"ok": False, "error": "Chek rasmi topilmadi"}), 400

    dep_id = uuid.uuid4().hex[:10]
    data = load_data()
    data["pending_deposits"][dep_id] = {
        "user_id": user_id,
        "username": username,
        "amount": amount,
        "status": "pending",
    }
    save_data(data)

    user_label = f"@{username}" if username and not username.startswith("@") else (username or f"ID:{user_id}")
    caption = (
        "💳 Yangi chek (KHAMIDOV UC)\n"
        f"User: {user_label} ({user_id})\n"
        f"Summa: {fmt_sum(amount)}\n"
        f"ID: {dep_id}"
    )

    reply_markup = json.dumps({
        "inline_keyboard": [[
            {"text": "✅ Tasdiqlash", "callback_data": f"approve:{dep_id}"},
            {"text": "❌ Rad etish", "callback_data": f"reject:{dep_id}"},
        ]]
    })

    photo_bytes = photo.read()
    filename = photo.filename or "receipt.jpg"
    mimetype = photo.mimetype or "image/jpeg"

    res = tg_api(
        "sendPhoto",
        payload={
            "chat_id": ADMIN_ID,
            "caption": caption,
            "reply_markup": reply_markup,
        },
        files={"photo": (filename, photo_bytes, mimetype)},
    )

    if not res.get("ok"):
        return jsonify({"ok": False, "error": res.get("description", "Telegram xatosi")}), 500

    return jsonify({"ok": True, "deposit_id": dep_id})


@app.route("/api/order", methods=["POST", "OPTIONS"])
def api_order():
    if request.method == "OPTIONS":
        return ("", 204)

    body = request.get_json(silent=True) or {}
    user_id = str(body.get("user_id", "0")).strip()
    username = (body.get("username") or "").strip()
    item = (body.get("item") or "").strip()
    pubg_id = (body.get("pubg_id") or "").strip()
    price = int(body.get("price", 0) or 0)

    if not item or price <= 0:
        return jsonify({"ok": False, "error": "Ma'lumotlar to'liq emas"}), 400
    if not pubg_id:
        return jsonify({"ok": False, "error": "Xarid qilish uchun PUBG ID kiriting"}), 400

    current = get_balance(user_id)
    if current < price:
        return jsonify({"ok": False, "error": "Balans yetarli emas"}), 400

    new_balance = set_balance(user_id, current - price)

    data = load_data()
    data["orders"].append({
        "user_id": user_id,
        "username": username,
        "item": item,
        "pubg_id": pubg_id,
        "price": price,
    })
    save_data(data)

    user_label = f"@{username}" if username and not username.startswith("@") else (username or f"ID:{user_id}")
    tg_api("sendMessage", {
        "chat_id": ADMIN_ID,
        "text": (
            "🛒 Yangi UC buyurtma (KHAMIDOV UC)\n"
            f"User: {user_label} ({user_id})\n"
            f"Paket: {item}\n"
            f"PUBG ID: {pubg_id}\n"
            f"Narxi: {fmt_sum(price)}"
        ),
    })

    return jsonify({"ok": True, "balance": new_balance})


@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json(silent=True) or {}

    message = update.get("message")
    if message:
        chat_id = message.get("chat", {}).get("id")
        text = (message.get("text") or "").strip()
        if chat_id:
            if text.startswith("/start"):
                payload = {
                    "chat_id": chat_id,
                    "text": "KHAMIDOV UC botiga xush kelibsiz! Pastdagi tugma orqali do'konni oching.",
                }
                if WEBAPP_URL:
                    payload["reply_markup"] = {
                        "inline_keyboard": [[{
                            "text": "💎 Do'konni ochish",
                            "web_app": {"url": WEBAPP_URL},
                        }]]
                    }
                tg_api("sendMessage", payload)
            elif text.startswith("/id"):
                tg_api("sendMessage", {
                    "chat_id": chat_id,
                    "text": f"Sizning Telegram ID: {chat_id}",
                })
        return jsonify({"ok": True})

    cb = update.get("callback_query")
    if cb:
        cb_id = cb.get("id")
        from_id = int((cb.get("from") or {}).get("id", 0) or 0)
        data_str = (cb.get("data") or "").strip()
        msg = cb.get("message") or {}
        chat_id = msg.get("chat", {}).get("id")
        message_id = msg.get("message_id")

        if from_id != ADMIN_ID:
            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": "Faqat admin tasdiqlay oladi.",
                "show_alert": True,
            })
            return jsonify({"ok": True})

        if ":" not in data_str:
            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": "Noma'lum amal.",
                "show_alert": True,
            })
            return jsonify({"ok": True})

        action, dep_id = data_str.split(":", 1)
        store = load_data()
        dep = store["pending_deposits"].get(dep_id)

        if not dep:
            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": "Chek topilmadi yoki allaqachon ko'rib chiqilgan.",
                "show_alert": True,
            })
            return jsonify({"ok": True})

        if dep.get("status") != "pending":
            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": f"Bu chek allaqachon: {dep.get('status')}",
                "show_alert": True,
            })
            return jsonify({"ok": True})

        target_user_id = str(dep["user_id"])
        amount = int(dep["amount"])

        if action == "approve":
            dep["status"] = "approved"
            store["balances"][target_user_id] = int(store["balances"].get(target_user_id, 0)) + amount
            save_data(store)
            new_bal = store["balances"][target_user_id]

            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": "Tasdiqlandi! Balans qo'shildi.",
                "show_alert": False,
            })
            if chat_id and message_id:
                old_cap = msg.get("caption") or ""
                tg_api("editMessageCaption", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "caption": old_cap + f"\n\n✅ TASDIQLANDI (Balans: {fmt_sum(new_bal)})",
                })
            if target_user_id.isdigit() and int(target_user_id) > 0:
                tg_api("sendMessage", {
                    "chat_id": int(target_user_id),
                    "text": f"✅ To'lovingiz tasdiqlandi! Balansingizga {fmt_sum(amount)} qo'shildi.\nJoriy balans: {fmt_sum(new_bal)}",
                })

        elif action == "reject":
            dep["status"] = "rejected"
            save_data(store)

            tg_api("answerCallbackQuery", {
                "callback_query_id": cb_id,
                "text": "Rad etildi.",
                "show_alert": False,
            })
            if chat_id and message_id:
                old_cap = msg.get("caption") or ""
                tg_api("editMessageCaption", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "caption": old_cap + "\n\n❌ RAD ETILDI",
                })
            if target_user_id.isdigit() and int(target_user_id) > 0:
                tg_api("sendMessage", {
                    "chat_id": int(target_user_id),
                    "text": f"❌ {fmt_sum(amount)} miqdoridagi chek rad etildi. Savollar bo'lsa admin bilan bog'laning.",
                })

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
