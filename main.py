import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InputFile
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: Message):
    image_path = os.path.join(os.path.dirname(__file__), "images", "presentation.jpg")

    if not os.path.exists(image_path):
        await message.answer("❌ Картинка не найдена. Попробуй позже.")
        return

    image = InputFile(image_path)
    await message.answer_photo(image, caption="""
<b>🤖 Добро пожаловать!</b>

Этот бот — ваш будущий менеджер по продажам:
• Отвечает мгновенно
• Продаёт 24/7
• Никогда не устает

💬 Напишите что-нибудь, и увидите его в деле!
""")

async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

app = web.Application()
app.on_startup.append(on_startup)
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=8080)
