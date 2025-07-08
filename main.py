import os
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()


@dp.message()
async def handle_message(message: Message):
    user_name = message.from_user.first_name or "друг"
    if message.text.lower() in ["/start", "старт"]:
        await message.answer(f"👋 Привет, {user_name}!\n\n"
                             "Я — SmartCloserBot 🤖\n"
                             "Готов показать, как Telegram-бот помогает продавать 24/7 💸\n\n"
                             "🔹 Автоматически отвечает клиентам\n"
                             "🔹 Ведёт по воронке и собирает заявки\n"
                             "🔹 Экономит время и продаёт без участия\n\n"
                             "👇 Нажми кнопку, чтобы увидеть отзывы и примеры")
    else:
        await message.answer("Я пока понимаю только команду /start 😇")


async def main():
    await bot.set_webhook(WEBHOOK_URL)
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    return app


if __name__ == "__main__":
    web.run_app(main(), port=int(os.getenv("PORT", 8080)))
