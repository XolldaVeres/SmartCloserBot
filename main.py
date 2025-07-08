# main.py

import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.webhook.aiohttp_server import setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    photo_path = "images/presentation.jpg"
    caption = "<b>Добро пожаловать!</b>\n\n📌 Я — умный Telegram-бот-продавец, который работает 24/7.\n\n🧠 Могу:\n— показать примеры\n— ответить на вопросы\n— презентовать товар или услугу\n— и даже подключить ИИ-ассистента.\n\nНапишите, что вас интересует или нажмите на кнопки 👇"
    await message.answer_photo(photo=open(photo_path, "rb"), caption=caption)

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(bot: Bot):
    await bot.delete_webhook()

def main():
    app = web.Application()
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    dp.include_router(dp)  # включаем сам себя как роутер

    setup_application(app, dp, path="/")  # путь без приставки

    logging.basicConfig(level=logging.INFO)
    web.run_app(app, host="0.0.0.0", port=8080)

if __name__ == "__main__":
    main()
