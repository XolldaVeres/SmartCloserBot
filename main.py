import os
import asyncio
import logging
from fastapi import FastAPI
from aiogram import Bot, Dispatcher, F, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler

# Настройка логов
logging.basicConfig(level=logging.INFO)

# Переменные окружения
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Создание бота и диспетчера
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

# Хендлер команды /start
@dp.message(F.text == "/start")
async def start_handler(message: types.Message):
    await message.answer("Привет! Это SmartCloserBot 🤖")

    # Отправка фото из папки images
    if os.path.exists("images") and os.path.isdir("images"):
        for filename in sorted(os.listdir("images")):
            if filename.lower().endswith((".jpg", ".jpeg", ".png")):
                photo = FSInputFile(f"images/{filename}")
                await message.answer_photo(photo)

# Настройка вебхука при старте
@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(f"{WEBHOOK_URL}/webhook")
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
