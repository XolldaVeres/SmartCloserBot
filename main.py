import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils import executor
import openai

logging.basicConfig(level=logging.INFO)

API_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_KEY")
openai.api_key = OPENAI_KEY

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

# Меню кнопок
buttons = [
    [KeyboardButton("🔍 Что ты умеешь?"), KeyboardButton("💡 Почему это круто?")],
    [KeyboardButton("🚀 Хочу себе такого!"), KeyboardButton("📅 Назначить встречу")],
    [KeyboardButton("💬 Спросить ассистента")]
]
keyboard = ReplyKeyboardMarkup(buttons, resize_keyboard=True)

# Приветствие
@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    await bot.send_photo(
        message.chat.id,
        photo=open('images/2e90f34652a4071bf764822ee139f09d.jpg', 'rb'),
        caption=(
            "Привет! Я — *SmartCloser*, твой виртуальный ассистент‑продавец.\n\n"
            "🎯 Я не просто бот. Я — презентация, которая умеет:\n"
            "• рассказывать\n"
            "• убеждать\n"
            "• подогревать клиента\n"
            "• доводить до заявки\n\n"
            "Жми на кнопки ниже и убедись сам!"
        ),
        parse_mode='Markdown',
        reply_markup=keyboard
    )

# Обработка кнопок
@dp.message_handler(lambda m: m.text in ["🔍 Что ты умеешь?", "💡 Почему это круто?", "🚀 Хочу себе такого!", "📅 Назначить встречу"])
async def handle_buttons(message: types.Message):
    text = message.text
    if text == "🔍 Что ты умеешь?":
        await message.reply("Я могу вести умный, вовлекающий диалог, объяснять преимущества твоего продукта и превращать разговор в заявку.")
    elif text == "💡 Почему это круто?":
        await message.reply("Потому что это — самодостаточный продажник. Я показываю, как работает интеллект, и сами собой исчезают сомнения.")
    elif text == "🚀 Хочу себе такого!":
        await message.reply("Отлично! Скажи, пожалуйста, в каком часовом поясе ты и когда удобно пообщаться с создателем?")
    elif text == "📅 Назначить встречу":
        await message.reply("Напиши, пожалуйста, пару вариантов времени. Я сохраню и передам создателю!")

# Взаимодействие с ChatGPT
@dp.message_handler(lambda m: m.text not in ["/start"])
async def ai_assistant(message: types.Message):
    prompt = (
        f"Ты виртуальный ИИ‑ассистент SmartCloser.\n"
        f"Пользователь: «{message.text}»\n"
        "Ты — вежлив, человечен, лёгкий флирт и обаяние. Отвечай максимально убедительно.\n"
    )
    resp = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role":"user", "content": prompt}]
    )
    answer = resp.choices[0].message.content
    await message.reply(answer)

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
