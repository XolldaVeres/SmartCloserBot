import os
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, Update
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()


@dp.message(commands=["start"])
async def cmd_start(message: types.Message):
    # Отправка изображения презентации
    photo = FSInputFile("images/presentation.jpg")
    await message.answer_photo(photo)

    # Продающий текст под фото
    await message.answer(
        "<b>🚀 Telegram-Бот, который продаёт за вас 24/7</b>\n\n"
        "🧠 Отвечает на вопросы клиентов\n"
        "📸 Показывает товар или услугу красиво\n"
        "🤖 Ведёт диалог и подталкивает к покупке\n"
        "🧾 Работает с отзывами, ссылками, преимуществами\n\n"
        "💼 Такой бот — это ваш менеджер, который не спит, не ошибается и продаёт без усталости.\n\n"
        "<b>Хотите себе такого?</b> Нажмите 👉 <i>«Задать вопрос»</i> или просто напишите мне в ответ 😉"
    )


@app.post("/webhook")
async def telegram_webhook(req: Request):
    data = await req.json()
    update = Update.model_validate(data)
    await dp.feed_update(bot, update)
    return {"ok": True}


@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)
