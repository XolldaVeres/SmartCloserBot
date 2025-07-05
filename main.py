import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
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
async def handle_start(message: types.Message):
    image_path = "images/photo1.jpg"

    if not os.path.exists(image_path):
        await message.answer("😔 Картинка презентации не найдена.")
        return

    photo = FSInputFile(image_path)
    caption = (
        "<b>✨ SmartCloser Bot ✨</b>\n\n"
        "Добро пожаловать! Этот бот — не просто ассистент.\n"
        "Он умеет:\n"
        "• Вовлекать клиента 🔥\n"
        "• Отвечать на возражения 💬\n"
        "• Закрывать продажи 🚀\n\n"
        "Всё это — без выходных и с идеальной вежливостью.\n"
        "<i>Представьте, как он экономит ваше время и увеличивает прибыль...</i>"
    )
    await message.answer_photo(photo=photo, caption=caption, parse_mode=ParseMode.HTML)

@dp.message()
async def handle_message(message: types.Message):
    await message.answer("💡 Напиши /start, чтобы увидеть, на что я способен!")

async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

app = web.Application()
app.on_startup.append(on_startup)
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=8080)
