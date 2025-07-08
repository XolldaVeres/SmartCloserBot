# 📁 main.py (Готовый шаблон)
import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.webhook.aiohttp_server import setup_application
from aiogram.client.default import DefaultBotProperties
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()

# ✅ /start
@router.message(F.text == "/start")
async def start_handler(message: Message):
    await message.answer("✅ Бот запущен! Всё работает. 🚀")

# 📌 Пример кнопки
@router.message(F.text == "📌 Демо")
async def demo_handler(message: Message):
    await message.answer("Вот демо-ответ. Здесь может быть фото, кнопки и т.д.")

# 🚀 Webhook регистрация
async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    await setup_application(app, dp, bot=bot)
    return app

if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=8080)
