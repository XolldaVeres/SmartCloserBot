import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils import executor
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("TOKEN")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Кнопки
main_kb = ReplyKeyboardMarkup(resize_keyboard=True)
main_kb.add(KeyboardButton("🚀 Что я умею")).add(KeyboardButton("💬 Отзывы и кейсы")).add(KeyboardButton("📞 Связаться"))

# Старт
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    await message.answer("Привет! Я — бот-презентация 🤖\nПокажу, на что способен. Выберите опцию ниже:", reply_markup=main_kb)

@dp.message_handler(lambda message: message.text == "🚀 Что я умею")
async def show_skills(message: types.Message):
    await message.answer("Я умею:\n• Автоматизировать продажи\n• Общаться с клиентами как ассистент\n• Собирать заявки и обрабатывать их\n• Вести переписку, назначать встречи, уточнять задачи")

@dp.message_handler(lambda message: message.text == "💬 Отзывы и кейсы")
async def show_reviews(message: types.Message):
    await message.answer("📌 Отзывы и кейсы:\n— Бот-продажник, увеличил заявки в 3 раза\n— ИИ-ассистент, полностью заменил менеджера\n\nСкоро добавлю живые отзывы 🙌")

@dp.message_handler(lambda message: message.text == "📞 Связаться")
async def contact(message: types.Message):
    await message.answer("Напишите мне: @ваш_ник\nили оставьте заявку здесь и я свяжусь с вами лично 💼")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
