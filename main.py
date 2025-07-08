from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import os
import asyncio
from pathlib import Path

# Получаем токен и URL из переменных окружения
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Инициализация бота и диспетчера
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Путь к изображениям
BASE_DIR = Path(__file__).resolve().parent
REVIEWS_DIR = BASE_DIR / "images" / "reviews"
PRESENTATION_PATH = BASE_DIR / "images" / "presentation.jpg"

@dp.message(commands=["start"])
async def start(message: types.Message):
    user_name = message.from_user.first_name or "друг"
    text = (
        f"👋 Привет, {user_name}!\n\n"
        f"Готов показать, как Telegram-бот помогает продавать 24/7 🧠\n\n"
        f"🤖 Автоматически отвечает клиентам\n"
        f"📩 Ведёт по воронке и собирает заявки\n"
        f"⏱ Экономит время и продаёт без участия\n\n"
        f"👇 Нажми кнопку, чтобы увидеть отзывы и примеры"
    )
    photo = FSInputFile(PRESENTATION_PATH)
    await message.answer_photo(photo, caption=text)

@dp.message(lambda msg: "отзывы" in msg.text.lower() or "примеры" in msg.text.lower())
async def show_reviews(message: types.Message):
    media = []
    for image_file in sorted(REVIEWS_DIR.glob("*.jpg")):
        media.append(types.InputMediaPhoto(media=FSInputFile(image_file)))

    if media:
        await message.answer_media_group(media)
    else:
        await message.answer("Отзывы пока не загружены.")

# Настройка webhook
async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(bot: Bot):
    await bot.delete_webhook()

def create_app():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot, on_startup=on_startup, on_shutdown=on_shutdown)
    return app

# Подключаем роутеры (обязательно, иначе ошибка)
dp.include_router(dp)  # ← это добавляет корневой роутер, чтобы избежать ValueError

app = create_app()

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=8080)
