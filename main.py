import os
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Update
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()


# 📍 Обработка команды /start
@dp.message(commands=["start"])
async def cmd_start(message: types.Message):
    await message.answer("👋 Привет! Я SmartCloserBot — презентационный Telegram-бот, готовый продавать за тебя 24/7. Напиши мне любой вопрос!")


# 📍 Webhook-приёмник от Telegram
@app.post("/webhook")
async def telegram_webhook(req: Request):
    data = await req.json()
    update = Update.model_validate(data)
    await dp.feed_update(bot, update)
    return {"ok": True}


# 📍 Установка webhook при запуске
@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)
