import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.utils.markdown import hbold
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from openai import OpenAI

# Load environment variables
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
logging.basicConfig(level=logging.INFO)

# Start command handler
@dp.message(F.text == "/start")
async def start_handler(message: types.Message):
    image_path = "images/presentation.jpg"
    try:
        image = FSInputFile(image_path)
        caption = (
            "<b>Привет! 👋</b>\n\n"
            "Позволь показать, как Telegram-бот может стать твоим незаменимым помощником в продажах:\n\n"
            "✨ <b>Автоматически общается с клиентами 24/7</b>\n"
            "⚡ Мгновенно отвечает на вопросы\n"
            "🚀 Проводит клиента по воронке\n"
            "📖 Закрывает сделки — пока ты отдыхаешь\n\n"
            "🌟 Это не просто бот. Это инструмент для роста.\n"
            "Напиши /help, чтобы узнать, на что он ещё способен!"
        )
        await message.answer_photo(photo=image, caption=caption)
    except Exception as e:
        logging.error(f"Image not found or error: {e}")
        await message.answer("⚠️ Картинка презентации не найдена.")

# Help command handler
@dp.message(F.text == "/help")
async def help_handler(message: types.Message):
    text = (
        "💡 <b>Что умеет бот:</b>\n\n"
        "1️⃣ Отвечает клиентам мгновенно\n"
        "2️⃣ Экономит твоё время и деньги\n"
        "3️⃣ Продаёт даже когда ты спишь\n"
        "4️⃣ Увлекает, вовлекает и дожимает\n"
        "5️⃣ Можно встроить голос и ИИ\n\n"
        "🎁 <b>АКЦИЯ:</b> Хочешь сэкономить 30%?\n"
        "Расскажи о боте друзьям или оставь отзыв — и получи скидку на следующего!"
    )
    await message.answer(text)

# Custom message handler with OpenAI
@dp.message()
async def handle_message(message: types.Message):
    prompt = message.text
    client = OpenAI(api_key=OPENAI_API_KEY)
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты умный Telegram-бот для продаж. Отвечай кратко, живо, по делу и с энтузиазмом."},
                {"role": "user", "content": prompt},
            ]
        )
        reply = response.choices[0].message.content
        await message.answer(reply)
    except Exception as e:
        logging.error(f"OpenAI error: {e}")
        await message.answer("⚠️ Что-то пошло не так. Попробуй позже.")

# Launch webhook
async def on_startup(app):
    await bot.set_webhook(os.getenv("WEBHOOK_URL"))

app = web.Application()
app.on_startup.append(on_startup)
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == '__main__':
    web.run_app(app, host="0.0.0.0", port=8080)
