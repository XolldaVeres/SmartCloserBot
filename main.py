import os
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()


@dp.message(commands=["start"])
async def start_handler(message: types.Message):
    await message.answer("Привет! Это SmartCloserBot 🤖")

    # Пример: Отправка всех фото из папки /images
    photo_dir = "images"
    if os.path.isdir(photo_dir):
        for filename in sorted(os.listdir(photo_dir)):
            if filename.lower().endswith((".jpg", ".jpeg", ".png")):
                path = os.path.join(photo_dir, filename)
                photo = FSInputFile(path)
                await message.answer_photo(photo)

# Устанавливаем webhook при запуске
@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(f"{WEBHOOK_URL}")

# Настройка маршрутов FastAPI для aiogram
@app.on_event("startup")
async def setup_webhook():
    webhook_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    setup_application(app, dispatcher=dp, bot=bot)

