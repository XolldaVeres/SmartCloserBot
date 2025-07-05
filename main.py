import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from openai import AsyncOpenAI

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, default=types.DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
openai_client = AsyncOpenAI()

logging.basicConfig(level=logging.INFO)

@dp.message(F.text)
async def handle_message(message: types.Message):
    text = message.text.lower()

    if text == "/start":
        photo = FSInputFile("images/2e90f34652a407b1bf764822ee139f09dj.jpg")
        await message.answer_photo(
            photo,
            caption=(
                "<b>🤖 SmartCloserBot</b> — твой личный помощник в продажах\n\n"
                "Привет! Я — бот-презентация.\n"
                "Я не просто болтаю, я умею продавать. Хочешь такого же?\n\n"
                "🟣 Нажми /buy чтобы получить своего\n"
                "🧠 Или /test чтобы проверить мой интеллект"
            )
        )
    elif text == "/buy":
        await message.answer("🔗 Отлично! Напиши @XollidaVeres и получи такого же бота, заточенного под твой бизнес 💼")
    elif text == "/test":
        await message.answer("💬 Введи любой вопрос — я отвечу как ИИ-консультант по продажам!")
    else:
        response = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": message.text}],
            temperature=0.7
        )
        answer = response.choices[0].message.content
        await message.answer(answer)

app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=8080)
