import os
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, Update
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()


@dp.message(F.text == "/start")
async def cmd_start(message: types.Message):
    photo = FSInputFile("images/presentation.jpg")
    await message.answer_photo(photo)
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
    try:
        data = await req.json()
        update = Update.model_validate(data)
        await dp.feed_update(bot, update)
    except Exception as e:
        print("Webhook error:", e)
    return {"ok": True}


@app.on_event("startup")
async def startup():
    await bot.set_webhook(f"{WEBHOOK_URL}/webhook")
