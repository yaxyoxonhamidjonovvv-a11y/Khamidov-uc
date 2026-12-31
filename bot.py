import json
import os
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot
from telebot import types

BOT_TOKEN = os.environ.get("BOT_TOKEN", "import json
import os
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot
from telebot import types

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is not set")

ADMIN_ID = int(os.environ.get("ADMIN_ID", "8578660120"))
WEBAPP_URL = "https://yaxyoxonhamidjonovvv-a11y.github.io/Khamidov-uc/"
DB_PATH = "orders.db"

bot = telebot.TeleBot(BOT_TOKEN)


def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            uc_amount INTEGER NOT NULL,
            player_id TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def save_order(user_id, username, uc_amount, player_id, status="new"):
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO orders (user_id, username, uc_amount, player_id, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, username, uc_amount, player_id, status),
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return order_id


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


@bot.message_handler(commands=["start"])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(
        types.KeyboardButton(
            "KHAMIDOV UC",
            web_app=types.WebAppInfo(url=WEBAPP_URL),
        )
    )
    bot.send_message(
        message.chat.id,
        "Salom! Pastdagi KHAMIDOV UC tugmasini bosib, buyurtma bering.",
        reply_markup=kb,
    )


@bot.message_handler(commands=["order"])
def order(message):
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit():
        bot.reply_to(message, "Format noto'g'ri. Masalan: /order 60 5127516447")
        return

    uc_amount = int(parts[1])
    player_id = parts[2].strip()
    user = message.from_user
    username = user.username or user.first_name or "user"

    order_id = save_order(user.id, username, uc_amount, player_id)

    bot.reply_to(
        message,
        f"Buyurtma #{order_id} qabul qilindi: {uc_amount} UC | ID: {player_id}",
    )
    bot.send_message(
        ADMIN_ID,
        (
            f"Yangi buyurtma #{order_id}\n"
            f"User: @{user.username or username} ({user.id})\n"
            f"UC: {uc_amount}\n"
            f"Player ID: {player_id}"
        ),
    )


@bot.message_handler(content_types=["web_app_data"])
def web_app_order(message):
    try:
        data = json.loads(message.web_app_data.data)
        uc_raw = data.get("uc") or data.get("uc_amount")
        uc_amount = int(uc_raw)
        player_id = str(
            data.get("player_id") or data.get("playerId") or ""
        ).strip()
        if uc_amount <= 0 or not player_id:
            raise ValueError("Invalid order data")
    except Exception:
        bot.send_message(
            message.chat.id,
            "Ma'lumotni o'qishda xato bo'ldi. Qayta urinib ko'ring.",
        )
        return

    user = message.from_user
    username = user.username or user.first_name or "user"
    order_id = save_order(user.id, username, uc_amount, player_id)

    bot.send_message(
        message.chat.id,
        f"Buyurtma #{order_id} qabul qilindi: {uc_amount} UC | ID: {player_id}",
    )
    bot.send_message(
        ADMIN_ID,
        (
            f"Yangi buyurtma #{order_id}\n"
            f"User: @{user.username or username} ({user.id})\n"
            f"UC: {uc_amount}\n"
            f"Player ID: {player_id}"
        ),
    )


if __name__ == "__main__":
    init_db()
    threading.Thread(target=start_health_server, daemon=True).start()

    while True:
        try:
            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True,
            )
        except Exception as e:
            print(f"Polling error: {e}")
            time.sleep(5)
").strip()
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is not set")

ADMIN_ID = int(os.environ.get("ADMIN_ID", "8578660120"))
WEBAPP_URL = "https://yaxyoxonhamidjonovvv-a11y.github.io/Khamidov-uc/"
DB_PATH = "orders.db"

bot = telebot.TeleBot(BOT_TOKEN)


def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            uc_amount INTEGER NOT NULL,
            player_id TEXT NOT NULL,
            status TEXT DEFAULT 'new',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def save_order(user_id, username, uc_amount, player_id, status="new"):
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO orders (user_id, username, uc_amount, player_id, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, username, uc_amount, player_id, status),
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return order_id


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


@bot.message_handler(commands=["start"])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(
        types.KeyboardButton(
            "KHAMIDOV UC",
            web_app=types.WebAppInfo(url=WEBAPP_URL),
        )
    )
    bot.send_message(
        message.chat.id,
        "Salom! Pastdagi KHAMIDOV UC tugmasini bosib, buyurtma bering.",
        reply_markup=kb,
    )


@bot.message_handler(commands=["order"])
def order(message):
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit():
        bot.reply_to(message, "Format noto'g'ri. Masalan: /order 60 5127516447")
        return

    uc_amount = int(parts[1])
    player_id = parts[2].strip()
    user = message.from_user
    username = user.username or user.first_name or "user"

    order_id = save_order(user.id, username, uc_amount, player_id)

    bot.reply_to(
        message,
        f"Buyurtma #{order_id} qabul qilindi: {uc_amount} UC | ID: {player_id}",
    )
    bot.send_message(
        ADMIN_ID,
        (
            f"Yangi buyurtma #{order_id}\n"
            f"User: @{user.username or username} ({user.id})\n"
            f"UC: {uc_amount}\n"
            f"Player ID: {player_id}"
        ),
    )


@bot.message_handler(content_types=["web_app_data"])
def web_app_order(message):
    try:
        data = json.loads(message.web_app_data.data)
        uc_raw = data.get("uc") or data.get("uc_amount")
        uc_amount = int(uc_raw)
        player_id = str(
            data.get("player_id") or data.get("playerId") or ""
        ).strip()
        if uc_amount <= 0 or not player_id:
            raise ValueError("Invalid order data")
    except Exception:
        bot.send_message(
            message.chat.id,
            "Ma'lumotni o'qishda xato bo'ldi. Qayta urinib ko'ring.",
        )
        return

    user = message.from_user
    username = user.username or user.first_name or "user"
    order_id = save_order(user.id, username, uc_amount, player_id)

    bot.send_message(
        message.chat.id,
        f"Buyurtma #{order_id} qabul qilindi: {uc_amount} UC | ID: {player_id}",
    )
    bot.send_message(
        ADMIN_ID,
        (
            f"Yangi buyurtma #{order_id}\n"
            f"User: @{user.username or username} ({user.id})\n"
            f"UC: {uc_amount}\n"
            f"Player ID: {player_id}"
        ),
    )


if __name__ == "__main__":
    init_db()
    threading.Thread(target=start_health_server, daemon=True).start()

    while True:
        try:
            bot.infinity_polling(
                timeout=30,
                long_polling_timeout=30,
                skip_pending=True,
            )
        except Exception as e:
            print(f"Polling error: {e}")
            time.sleep(5)
