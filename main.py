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

@dp.message(F.text)
async def handle_text(message: Message):
    photo_path = "images/photo1.jpg"
    photo = FSInputFile(photo_path)
    await message.answer_photo(photo=photo, caption="""
<b>🤖 SmartCloserBot</b> — ваш персональный ассистент продаж!

📌 <i>Что он умеет?</i>
• Вежливо встречает клиента и задаёт правильные вопросы
• Делает презентацию продукта/услуги прямо в чате
• Отвечает на частые вопросы (FAQ)
• Подталкивает к покупке и собирает заявки 💬

💡 <b>Почему это работает?</b>
1. Клиенту не нужно звонить — всё в Telegram
2. Он не теряется — бот ведёт его по воронке
3. Это 24/7 автоматизация — без лишних затрат на менеджеров

📈 Результат? Увеличение заявок, экономия времени и рост продаж.

✨ <i>Хочешь такого же помощника в свой бизнес?</i>
Напиши прямо сюда или оставь заявку — расскажу, покажу и соберу под ключ.
""")

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(bot: Bot):
    await bot.delete_webhook()

app = web.Application()
app["bot"] = bot

SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot, on_startup=on_startup, on_shutdown=on_shutdown)

if __name__ == "__main__":
    web.run_app(app, port=8080)
