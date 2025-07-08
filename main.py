from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Update
import os

TOKEN = os.getenv("TG_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

@app.post("/webhook")
async def webhook_handler(request: Request):
    data = await request.json()
    update = Update.model_validate(data)
    await dp._process_update(bot, update)
    return {"ok": True}

@dp.message()
async def start_handler(message):
    await message.answer("✅ Бот работает. Привет!")

# Установка вебхука на старте
@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)
