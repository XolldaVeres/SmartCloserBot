import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, Message
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
openai = OpenAI(api_key=OPENAI_KEY)

@dp.message(CommandStart())
async def handle_start(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    await message.answer_photo(
        photo=photo,
        caption="<b>🤖 Здравствуй! Я бот-продавец нового поколения!</b>\n\n"
                "Представь: твой клиент заходит — и тут же попадает в диалог, "
                "где ему всё объяснят, помогут, продадут — и всё это без участия менеджера.\n\n"
                "💡 Это экономия времени.\n"
                "💬 Это эффективное общение 24/7.\n"
                "🚀 Это продажи на автопилоте.\n\n"
                "Готов пример? Напиши мне что-нибудь!"
    )

@dp.message()
async def handle_message(message: Message):
    user_text = message.text

    response = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": user_text}],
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
