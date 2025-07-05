import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, default=types.DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(CommandStart())
async def handle_start(message: Message):
    photo_path = "images/photo1.jpg"
    image = FSInputFile(photo_path)
    caption = (
        "<b>Добро пожаловать в SmartCloserBot!</b>\n\n"
        "<i>Этот бот создан для того, чтобы продавать за вас. 🤖💬</i>\n\n"
        "📸 Ниже — пример того, как может выглядеть визуальное сопровождение\n"
        "🧠 Он может рассказывать, подсказывать, закрывать клиента на покупку\n"
        "⏱ Экономит время и работает 24/7\n\n"
        "<b>Попробуйте прямо сейчас написать любой вопрос, связанный с продуктом!</b>"
    )
    await bot.send_photo(chat_id=message.chat.id, photo=image, caption=caption)

@dp.message(F.text)
async def fallback(message: Message):
    await message.answer("✨ Я демонстрационный бот и пока умею только принимать приветствия! Напиши /start ✨")

async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

app = web.Application()
app.on_startup.append(on_startup)
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=8080)
