import json
import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8370651939:AAELIjvet66SLZMr9EDP9gEFB7NCmGxKjI8").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8578660120"))
WEBAPP_URL = "https://yaxyoxonhamidjonovvv-a11y.github.io/Khamidov-uc/"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")

bot = telebot.TeleBot(BOT_TOKEN)


def shop_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton(
            text="🚀 Do'konni ochish",
            web_app=WebAppInfo(url=WEBAPP_URL),
        )
    )
    return kb


@bot.message_handler(commands=["start"])
def handle_start(message):
    text = (
        "🎮 <b>KHAMIDOV UC</b>\n"
        "PUBG Mobile Global UC va paketlarni tez va xavfsiz sotib oling 💎\n\n"
        "👇 Do'konni ochish uchun tugmani bosing:"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=shop_keyboard())


@bot.message_handler(commands=["shop"])
def handle_shop(message):
    text = (
        "🎮 <b>KHAMIDOV UC</b>\n"
        "PUBG Mobile UC va o'yin donatlarini tez va xavfsiz sotib oling 💎\n\n"
        "👇 Do'konni ochish uchun tugmani bosing:"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=shop_keyboard())


@bot.message_handler(content_types=["web_app_data"])
def handle_webapp_data(message):
    raw = message.web_app_data.data
    try:
        data = json.loads(raw)
    except Exception:
        bot.send_message(message.chat.id, "Ma'lumot o'qilmadi.")
        return

    user = message.from_user
    username = f"@{user.username}" if user.username else f"ID: {user.id}"

    if data.get("action") == "order":
        msg = (
            "🛒 <b>Yangi buyurtma (KHAMIDOV UC)</b>\n"
            f"Xaridor: {username}\n"
            f"Bo'lim: {data.get('type')}\n"
            f"Paket: {data.get('item')}\n"
            f"Narx: {data.get('price')} so'm\n"
            f"PUBG ID: <code>{data.get('pubg_id')}</code>"
        )
        if ADMIN_ID:
            bot.send_message(ADMIN_ID, msg, parse_mode="HTML")
        bot.send_message(message.chat.id, "✅ Buyurtmangiz qabul qilindi! Admin tekshirgach yetkaziladi.")
    elif data.get("action") == "deposit":
        msg = (
            "💳 <b>Hisobni to'ldirish so'rovi</b>\n"
            f"Xaridor: {username}\n"
            f"Summa: {data.get('amount')} so'm"
        )
        if ADMIN_ID:
            bot.send_message(ADMIN_ID, msg, parse_mode="HTML")
        bot.send_message(message.chat.id, "💳 To'lov so'rovi yuborildi. Chekni adminga yuboring.")


if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=25)
