import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, FSInputFile
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import setup_application
from aiohttp.web import Application
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
router = Router()
dp = Dispatcher()
dp.include_router(router)

@router.message(F.text.lower() == "/start")
async def start_handler(message: Message):
    name = message.from_user.first_name or "друг"
    await message.answer(
        f"👋 Привет, <b>{name}</b>!\n\n"
        "Готов показать, как Telegram-бот помогает продавать 24/7 🧠\n\n"
        "🤖 Автоматически отвечает клиентам\n"
        "📩 Ведёт по воронке и собирает заявки\n"
        "⏱ Экономит время и продаёт без участия\n\n"
        "👇 Нажми кнопку, чтобы увидеть отзывы и примеры"
    )

@router.message(F.text.lower().in_({"отзывы", "покажи отзывы"}))
async def show_reviews(message: Message):
    folder = "images/reviews"
    files = sorted([
        f for f in os.listdir(folder)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ])
    for file in files:
        path = os.path.join(folder, file)
        photo = FSInputFile(path)
        await message.answer_photo(photo, caption="📝 Отзыв клиента")

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

def create_app():
    app = Application()
    dp.startup.register(on_startup)
    app["bot"] = bot
    setup_application(app, dp, bot=bot)
    return app

app = create_app()
