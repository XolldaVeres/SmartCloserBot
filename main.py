import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.executor import start_webhook
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("TOKEN")
WEBHOOK_HOST = os.getenv("WEBHOOK_URL")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Клавиатура
main_kb = ReplyKeyboardMarkup(resize_keyboard=True)
main_kb.add(KeyboardButton("🤖 Что я умею")).add(KeyboardButton("📱 Отзывы и кейсы")).add(KeyboardButton("📬 Связаться"))

@dp.message_handler(commands=["start"])
async def send_welcome(message: types.Message):
    await message.answer("Привет! Я — бот-презентация 🤖\n\nВыбери опцию ниже:", reply_markup=main_kb)

@dp.message_handler(lambda message: message.text == "🤖 Что я умею")
async def show_skills(message: types.Message):
    await message.answer("🚀 Умею:\n- Автоматизировать продажи\n- Общаться с клиентами как ассистент\n- Собирать заявки\n- Проводить презентации\n- Отвечать на любые вопросы\n\nНа базе ChatGPT!")

@dp.message_handler(lambda message: message.text == "📱 Отзывы и кейсы")
async def show_reviews(message: types.Message):
    await message.answer("💬 Отзывы и кейсы:\n- Бот-продавец увеличил заявки в 3 раза\n- Полностью заменил менеджера по продажам\n\n⚡️ Скоро добавлю живые примеры!")

@dp.message_handler(lambda message: message.text == "📬 Связаться")
async def contact(message: types.Message):
    await message.answer("Напиши мне: @ваш_ник\nИли оставь заявку тут, и я свяжусь с тобой лично ✉️")

async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    await bot.delete_webhook()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    start_webhook(
        dispatcher=dp,
        webhook_path=WEBHOOK_PATH,
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8000)),
    )
