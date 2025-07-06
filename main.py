import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

# Настройка логов
logging.basicConfig(level=logging.INFO)

# Переменные из Railway
BOT_TOKEN = os.getenv("TOKEN") or os.getenv("TELEGRAM_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBHOOK_PATH = "/webhook"
WEBHOOK_HOST = "0.0.0.0"
WEBHOOK_PORT = int(os.getenv("PORT", 8080))  # Railway сам подставляет порт

# Мейн-рут для команд
router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer("👋 Привет! Я — SmartCloserBot: твой виртуальный ассистент–продавец. Чем могу помочь?")

@router.message()
async def echo(message: Message):
    await message.answer(f"Ты сказал: {message.text}\nА я могу показать тебе мои возможности!")

async def on_startup(bot: Bot):
    await bot.set_webhook(f"{WEBHOOK_URL}{WEBHOOK_PATH}")

# Основная логика
def main():
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    handler = SimpleRequestHandler(dispatcher=dp, bot=bot, handle_in_background=True)
    handler.register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)

    web.run_app(app, host=WEBHOOK_HOST, port=WEBHOOK_PORT)

if __name__ == "__main__":
    main()
