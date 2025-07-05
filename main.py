import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.executor import start_webhook
from dotenv import load_dotenv
import openai

load_dotenv()

API_TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_PATH = "/webhook"
WEBHOOK_FULL_URL = WEBHOOK_URL + WEBHOOK_PATH

openai.api_key = OPENAI_API_KEY

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Кнопки
main_kb = ReplyKeyboardMarkup(resize_keyboard=True)
main_kb.add(KeyboardButton("💡 Что я умею?"))
main_kb.add(KeyboardButton("📢 Отзывы и кейсы"))
main_kb.add(KeyboardButton("📞 Связаться"))

# Обработчики
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    await message.answer("Привет! Я – бот-презентация\n\nПокажу, на что способен. Выберите опцию ниже:", reply_markup=main_kb)

@dp.message_handler(lambda message: message.text == "💡 Что я умею?")
async def show_skills(message: types.Message):
    await message.answer("Я умею:\n\n✅ Автоматизировать продажи\n✅ Общаться с клиентами как ассистент\n✅ Собирать заявки и обрабатывать их\n✅ Вести переписку, назначать встречи и т.д.")

@dp.message_handler(lambda message: message.text == "📢 Отзывы и кейсы")
async def show_reviews(message: types.Message):
    await message.answer("Отзывы и кейсы:\n\n✅ Бот-продажник увеличил заявки в 3 раза\n✅ ИИ-ассистент заменил менеджера полностью\n\nСкоро добавлю живые отзывы")

@dp.message_handler(lambda message: message.text == "📞 Связаться")
async def contact(message: types.Message):
    await message.answer("Напишите мне: @ваш_ник\n\nИли оставьте заявку здесь, и я свяжусь с вами лично ✉️")

@dp.message_handler()
async def handle_custom(message: types.Message):
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "Ты помощник, который представляет ИИ-бота-продавца клиентам."},
            {"role": "user", "content": message.text}
        ]
    )
    await message.answer(response.choices[0].message.content)

async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_FULL_URL)

async def on_shutdown(dp):
    await bot.delete_webhook()

if __name__ == '__main__':
    start_webhook(
        dispatcher=dp,
        webhook_path=WEBHOOK_PATH,
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
