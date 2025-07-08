import os
import openai
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

openai.api_key = OPENAI_API_KEY

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    image_path = os.path.join(os.path.dirname(__file__), "images", "presentation.jpg")

    if not os.path.exists(image_path):
        await message.answer("Картинка презентации не найдена.")
        return

    image = FSInputFile(image_path)
    caption = (
        "<b>Привет! 👋</b>\n\n"
        "Позволь показать, как Telegram-бот может стать твоим незаменимым помощником в продажах:\n"
        "• Автоматически общается с клиентами 24/7 💬\n"
        "• Мгновенно отвечает на вопросы ⚡\n"
        "• Проводит клиента по воронке 🛍️\n"
        "• Экономит твои ресурсы и время ⏳\n\n"
        "🧠 Это не просто бот. Это инструмент для роста. Напиши /help, чтобы узнать, на что он ещё способен!"
    )
    await message.answer_photo(image, caption=caption)

@dp.message(Command("help"))
async def help_handler(message: types.Message):
    await message.answer("Этот бот демонстрирует, как можно автоматизировать продажи. Хочешь такого себе? Напиши — расскажу, как сделать :)")

@dp.message(Command("reviews"))
async def reviews_handler(message: types.Message):
    folder_path = os.path.join(os.path.dirname(__file__), "images", "reviews")
    if not os.path.exists(folder_path):
        await message.answer("Отзывы пока не загружены.")
        return

    files = sorted([
        f for f in os.listdir(folder_path)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    ])

    if not files:
        await message.answer("Отзывы пока не найдены.")
        return

    media_group = [
        types.InputMediaPhoto(
            media=FSInputFile(os.path.join(folder_path, file))
        ) for file in files[:10]
    ]

    if len(media_group) > 1:
        await message.answer_media_group(media_group)
    else:
        await message.answer_photo(media_group[0].media)

    await message.answer("💬 Хочешь такой же бот? Нажми /start или просто напиши.")

@dp.message()
async def ai_chat(message: types.Message):
    user_input = message.text

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "Ты умный Telegram-бот, помогающий в продажах."},
            {"role": "user", "content": user_input}
        ]
    )

    answer = response.choices[0].message.content
    await message.answer(answer)

app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, port=int(os.getenv("PORT", 8080)))
