import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InputMediaPhoto
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.webhook.aiohttp_server import setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Кнопки
def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="👀 Посмотреть отзывы", callback_data="show_reviews")
    return builder.as_markup()

# /start
@dp.message(F.text.in_({"/start", "старт", "Старт"}))
async def start(message: Message):
    user_name = message.from_user.first_name or "друг"
    await message.answer(
        f"👋 Привет, <b>{user_name}</b>!\n\n"
        "Я — Telegram-бот, который помогает продавать 24/7 🛍️\n"
        "📌 Автоматически отвечает клиентам\n"
        "📌 Ведёт по воронке и собирает заявки\n"
        "📌 Показывает примеры и продаёт без участия\n\n"
        "👇 Нажми кнопку, чтобы увидеть отзывы и примеры 👇",
        reply_markup=main_menu()
    )

# Отзывы
@dp.callback_query(F.data == "show_reviews")
async def show_reviews(callback: CallbackQuery):
    reviews_path = "images/reviews"
    image_files = sorted([
        f for f in os.listdir(reviews_path)
        if f.lower().endswith(('.jpg', '.jpeg', '.png'))
    ])

    if not image_files:
        await callback.message.answer("❌ Отзывы пока не загружены.")
        return

    media = [
        InputMediaPhoto(media=FSInputFile(f"{reviews_path}/{img}"))
        for img in image_files
    ]
    await bot.send_media_group(callback.message.chat.id, media)

    await callback.answer("Отзывы загружены ✅")

# Webhook
async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(app):
    await bot.delete_webhook()

def create_app():
    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    dp.include_routers()
    setup_application(app, dp, bot=bot)
    return app

app = create_app()

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=8080)
