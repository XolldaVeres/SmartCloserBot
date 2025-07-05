import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ParseMode
from aiogram.utils.executor import start_webhook
import openai

logging.basicConfig(level=logging.INFO)

API_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBAPP_HOST = "0.0.0.0"
WEBAPP_PORT = int(os.getenv("PORT", default=8080))

openai.api_key = OPENAI_KEY

if not API_TOKEN:
    raise ValueError("TELEGRAM_TOKEN is not set. Check your Railway variables.")

bot = Bot(token=API_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot)

# Кнопки меню
buttons = [
    [KeyboardButton("🔍 Что ты умеешь?"), KeyboardButton("💡 Почему это круто?")],
    [KeyboardButton("🚀 Хочу себе такого!"), KeyboardButton("📅 Назначить встречу")],
    [KeyboardButton("💬 Спросить ассистента")]
]
keyboard = ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Стартовое сообщение
@dp.message_handler(commands=['start'])
async def start_handler(message: types.Message):
    try:
        with open("images/2e90f34652a4071bf764822ee139f09d.jpg", "rb") as photo:
            await bot.send_photo(
                chat_id=message.chat.id,
                photo=photo,
                caption=(
                    "<b>Привет!</b> Я — <i>SmartCloser</i>, твой виртуальный ассистент-продавец.\n\n"
                    "🎯 Я не просто бот. Я — презентация, которая умеет:\n"
                    "• рассказывать\n• убеждать\n• подогревать клиента\n• доводить до заявки\n\n"
                    "Жми кнопки ниже и посмотри, как это работает."
                ),
                reply_markup=keyboard
            )
    except Exception as e:
        await message.reply(f"Ошибка загрузки изображения: {e}")

# Ответы на кнопки
@dp.message_handler(lambda m: m.text in ["🔍 Что ты умеешь?", "💡 Почему это круто?", "🚀 Хочу себе такого!", "📅 Назначить встречу"])
async def button_response(message: types.Message):
    if message.text == "🔍 Что ты умеешь?":
        await message.answer("Я умею вести умный диалог, обрабатывать возражения и превращать интерес в заявку.")
    elif message.text == "💡 Почему это круто?":
        await message.answer("Потому что я — идеальная демонстрация того, что умеет современный Telegram-бот с интеллектом.")
    elif message.text == "🚀 Хочу себе такого!":
        await message.answer("Потрясающе! Напиши, чем ты занимаешься — и я помогу подобрать формат.")
    elif message.text == "📅 Назначить встречу":
        await message.answer("Укажи удобное время, и я передам создателю. Мы свяжемся лично 💬")

# ChatGPT ассистент
@dp.message_handler(lambda m: m.text not in ["/start"])
async def smart_response(message: types.Message):
    prompt = f"Ты — виртуальный ассистент SmartCloser. Отвечай на вопросы клиента, продавай себя как продукт. Стиль: умный, вежливый, игривый.\nВопрос: {message.text}"
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        reply = response.choices[0].message.content
        await message.answer(reply)
    except Exception as e:
        await message.reply(f"Ошибка обращения к ИИ: {e}")

async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    logging.warning('Shutting down..')
    await bot.delete_webhook()
    logging.warning('Bye!')

if __name__ == '__main__':
    start_webhook(
        dispatcher=dp,
        webhook_path='',
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host=WEBAPP_HOST,
        port=WEBAPP_PORT
    )
