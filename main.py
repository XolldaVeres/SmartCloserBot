import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

# ВСТАВЛЕННЫЙ ТОКЕН БОТА
BOT_TOKEN = "8173347071:AAFhlfBLODCevu2xByZ5ZycKByKoxxQKd6A"
WEBHOOK_URL = "https://tg-bot-production-9ac6.up.railway.app/webhook"

# Настройка логов
logging.basicConfig(level=logging.INFO)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Обработчик команды /start
@dp.message()
async def start_handler(message: Message):
    if message.text == "/start":
        await message.answer("✅ Бот запущен. Всё работает! 🚀")

# Функция запуска
async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

# Запуск aiohttp-сервера
async def main():
    app = web.Application()
    dp.startup.register(on_startup)

    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp)

    port = int(os.getenv("PORT", 8080))
    return app

if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
