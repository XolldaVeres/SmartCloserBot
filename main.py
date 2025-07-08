from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.fsm.strategy import FSMStrategy
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import setup_application
from aiohttp import web
import os

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

router = Router()

@router.message(Command("start"))
async def start_handler(message: Message):
    await message.answer(
        "👋 Привет! Я SmartCloserBot\n\n"
        "Готов показать, как Telegram-бот помогает продавать 24/7 🌐\n\n"
        "🤖 Автоматически отвечает клиентам\n"
        "📩 Ведёт по воронке и собирает заявки\n"
        "⏳ Экономит время и продаёт без участия\n\n"
        "👇 Нажми кнопку, чтобы увидеть отзывы и примеры"
    )

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

def create_app():
    bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
    dp = Dispatcher(bot=bot, fsm_strategy=FSMStrategy.CHAT)
    dp.include_router(router)

    app = web.Application()
    app["bot"] = bot
    app["dispatcher"] = dp

    setup_application(app, dp, bot, on_startup=on_startup)
    return app

app = create_app()

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=8080)
