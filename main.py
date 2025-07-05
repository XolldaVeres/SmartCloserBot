import logging
import os

from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.executor import start_webhook
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Кнопки
main_kb = ReplyKeyboardMarkup(resize_keyboard=True)
main_kb.add(
    KeyboardButton("✨ Что я умею"),
    KeyboardButton("📩 Отзывы и кейсы"),
    KeyboardButton("📞 Связаться")
)

# Старт
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    await message.answer("Привет! Я — бот-презентация 🤖\n\nПокажу, на что способен. Выберите опцию ниже:", reply_markup=main_kb)

@dp.message_handler(lambda message: message.text == "✨ Что я умею")
async def show_skills(message: types.Message):
    await message.answer("🔧 Умею:\n— Автоматизировать продажи\n— Общаться с клиентами как ассистент\n— Собирать заявки и обрабатывать их\n— Вести переписку, назначать встречи, отправлять напоминания и многое другое")

@dp.message_handler(lambda message: message.text == "📩 Отзывы и кейсы")
async def show_reviews(message: types.Message):
    await message.answer("🧾 Отзывы и кейсы:\n— Бот-продажник, увеличил заявки в 3 раза\n— ИИ-ассистент, полностью заменил менеджера\n\nСкоро добавлю живые отзывы")

@dp.message_handler(lambda message: message.text == "📞 Связаться")
async def contact(message: types.Message):
    await message.answer("✉ Напишите мне: @ваш_ник\n(или оставьте заявку здесь и я свяжусь с вами лично 🤝)")

# Запуск
async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    await bot.delete_webhook()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    start_webhook(
        dispatcher=dp,
        webhook_path='',
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host="0.0.0.0",
        port=int(os.environ.get('PORT', 8080))
    )
