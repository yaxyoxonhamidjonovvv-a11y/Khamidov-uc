import os
import sqlite3
import telebot

BOT_TOKEN = os.getenv("BOT_TOKEN", "8370651939:AAELIjvet66SLZMr9EDP9gEFB7NCmGxKjI8")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8578660120"))

bot = telebot.TeleBot(BOT_TOKEN)


def init_db():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            uc_amount INTEGER,
            player_id TEXT,
            status TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "Salom! UC buyurtma berish uchun:\n"
        "/order <UC_miqdori> <Player_ID>\n"
        "Masalan: /order 60 5123456789",
    )


@bot.message_handler(commands=["order"])
def order(message):
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit():
        bot.reply_to(message, "Format noto‘g‘ri. Masalan: /order 60 5123456789")
        return

    uc_amount = int(parts[1])
    player_id = parts[2]
    user = message.from_user
    username = user.username or user.first_name or "user"

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO orders (user_id, username, uc_amount, player_id, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user.id, username, uc_amount, player_id, "pending"),
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    bot.reply_to(
        message,
        f"Buyurtma #{order_id} qabul qilindi: {uc_amount} UC | ID: {player_id}",
    )

    if ADMIN_ID:
        bot.send_message(
            ADMIN_ID,
            f"Yangi buyurtma #{order_id}\n"
            f"User: @{user.username} ({user.id})\n"
            f"UC: {uc_amount}\n"
            f"Player ID: {player_id}",
        )


if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
