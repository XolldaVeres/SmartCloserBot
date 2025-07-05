import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv
import openai

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

@dp.message(CommandStart())
async def handle_start(message: Message):
    image = FSInputFile("images/photo1.jpg")
    await message.answer_photo(
        photo=image,
        caption=(
            "<b>🤖 Добро пожаловать!</b>\n\n"
            "Этот бот — не просто бот, а <i>SmartCloser</i>:\n"
            "— мгновенно отвечает клиентам\n"
            "— ведёт продажи 24/7\n"
            "— создаёт доверие через грамотную речь\n\n"
            "✨ А главное — экономит твоё время и увеличивает прибыль.\n\n"
            "Спроси меня что угодно, я покажу, как работает умный бот для бизнеса 💬"
        )
    )

@dp.message()
async def handle_message(message: Message):
    user_input = message.text
    if not user_input:
        await message.answer("⛔ Пустое сообщение — не могу ответить.")
        return

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "Ты эксперт по продажам и клиентскому сервису, объясняешь с примерами и заботой."},
            {"role": "user", "content": user_input}
        ]
    )
    reply = response.choices[0].message.content
    await message.answer(reply)

async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

app = web.Application()
app.on_startup.append(on_startup)
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=8080)
