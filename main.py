import os
import asyncio
from fastapi import FastAPI
from aiogram import Bot, Dispatcher, types, F
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

# Получаем токен и URL вебхука из переменных окружения
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Создаём объекты бота и диспетчера
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

# Обработчик команды /start
@dp.message(F.text == "/start")
async def start_handler(message: types.Message):
    await message.answer("Привет! Это SmartCloserBot 🤖")

    photo_dir = "images"
    if os.path.isdir(photo_dir):
        for filename in sorted(os.listdir(photo_dir)):
            if filename.lower().endswith((".jpg", ".jpeg", ".png")):
                path = os.path.join(photo_dir, filename)
                photo = FSInputFile(path)
                await message.answer_photo(photo)

# Устанавливаем webhook при старте
@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(f"{WEBHOOK_URL}/webhook")

# Настраиваем FastAPI для приёма Telegram webhook
@app.on_event("startup")
async def setup_webhook():
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    await dp.start_polling(bot)  # нужно чтобы aiogram не завершался

# Обязательно отключаем polling (dp.run_polling(bot)) и используем webhook
