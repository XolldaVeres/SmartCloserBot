import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

@dp.message(F.text.in_({"/start", "старт"}))
async def start_handler(message: Message):
    name = message.from_user.first_name or "друг"
    await message.answer(f"👋 Привет, {name}!\n\n<b>Готов показать, как Telegram-бот помогает продавать 24/7 🧠</b>\n\n🤖 Автоматически отвечает клиентам\n📩 Ведёт по воронке и собирает заявки\n💼 Экономит время и продаёт без участия\n\n👇 Нажми кнопку, чтобы увидеть отзывы и примеры")

    photo = FSInputFile("images/presentation.jpg")
    await message.answer_photo(photo)

@dp.message(F.text.lower().in_({"отзывы", "покажи отзывы"}))
async def show_reviews(message: Message):
    review_folder = "images/reviews"
    review_files = sorted([
        f for f in os.listdir(review_folder) if f.endswith((".jpg", ".jpeg", ".png"))
    ])
    for filename in review_files:
        path = os.path.join(review_folder, filename)
        photo = FSInputFile(path)
        await message.answer_photo(photo)

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

def create_app():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    return app

if __name__ == "__main__":
    app = create_app()
    web.run_app(app, host="0.0.0.0", port=8080)
