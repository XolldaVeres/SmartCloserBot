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

# Обработчик команды /start
@router.message(F.text == "/start")
async def start_handler(message: Message):
    await message.answer("✅ Всё работает! Бот отвечает. 🚀")

# Установка вебхука при старте
async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

# Главная точка входа
def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    setup_application(app, dp, bot=bot)  # важно: без await
    web.run_app(app, host="0.0.0.0", port=8080)

if __name__ == "__main__":
    main()
