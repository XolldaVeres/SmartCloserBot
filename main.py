import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils import executor
from dotenv import load_dotenv
import openai

# Загрузка переменных окружения
load_dotenv()

API_TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Установка ключа OpenAI
openai.api_key = OPENAI_API_KEY

# Клавиатура
main_kb = ReplyKeyboardMarkup(resize_keyboard=True)
main_kb.add(
    KeyboardButton("🤖 Что я умею?"),
    KeyboardButton("🗣 Отзывы и кейсы"),
    KeyboardButton("📞 Связаться"),
    KeyboardButton("🧠 Задать вопрос")
)

# Команды
@dp.message_handler(commands=['start'])
async def send_welcome(message: types.Message):
    await message.answer("Привет! Я – бот-презентация 🤖\n\nПокажу, на что способен. Выберите опцию ниже 👇", reply_markup=main_kb)

@dp.message_handler(lambda message: message.text == "🤖 Что я умею?")
async def show_skills(message: types.Message):
    await message.answer("🛠 Я умею:\n— Автоматизировать продажи\n— Общаться как ассистент\n— Назначать встречи и собирать заявки\n— Давать консультации и многое другое!")

@dp.message_handler(lambda message: message.text == "🗣 Отзывы и кейсы")
async def show_reviews(message: types.Message):
    await message.answer("🔍 Скоро здесь появятся живые кейсы и отзывы!\nТы можешь стать первым — напиши мне!")

@dp.message_handler(lambda message: message.text == "📞 Связаться")
async def contact(message: types.Message):
    await message.answer("📩 Напиши: @ваш_ник\nили оставь заявку здесь, и я свяжусь лично.")

@dp.message_handler(lambda message: message.text == "🧠 Задать вопрос")
async def ask_ai(message: types.Message):
    await message.answer("✍️ Напиши свой вопрос, и я постараюсь ответить как умный ассистент.")
    dp.register_message_handler(answer_with_ai, content_types=types.ContentTypes.TEXT, state=None)

async def answer_with_ai(message: types.Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты — вежливый ассистент-презентация, отвечай кратко и интересно."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = response['choices'][0]['message']['content']
        await message.answer(reply)
    except Exception as e:
        await message.answer("❌ Ошибка при обращении к OpenAI.")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
