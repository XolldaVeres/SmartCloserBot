import logging
import re
import os

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage

import openai
import asyncio

# Получение переменных окружения
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

# Настройка OpenAI
openai.api_key = OPENAI_API_KEY

# Настройка Telegram-бота
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# Память сессий
user_sessions = {}

# Проверка на мусор
def is_gibberish(text):
    return bool(re.match(r"^[a-zA-Zа-яА-Я0-9 .,!?…()"'"\n\r\-+*%@:]+$", text)) is False or len(text.strip()) < 2

# Генерация ответа OpenAI
async def generate_response(user_id, message_text):
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": message_text})
    session = session[-8:]
    user_sessions[user_id] = session

    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай кратко, по делу, с доброжелательным тоном, без воды."},
            *session
        ],
        temperature=0.7
    )

    reply = response.choices[0].message.content
    user_sessions[user_id].append({"role": "assistant", "content": reply})
    return reply

# Главное меню
def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🤖 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="📩 Написать разработчику", url="https://t.me/your_username")],
    ])

@dp.message(CommandStart())
async def start_cmd(message: Message):
    await message.answer_photo(
        photo="https://i.ibb.co/Prj8mSg/promo-smartcloser.jpg",
        caption=(
            "<b>Привет! Я SmartCloser 🤖</b>\n\n"
            "Я представляю умнейших Telegram-ботов, которые:\n"
            "• Продают и отвечают 24/7 📊\n"
            "• Помогают пользователю и развлекают ✨\n"
            "• Автоматизируют заявки и общение 📩\n"
            "• Особенно сильно они нужны — ведь я такой 😎\n\n"
            "Нажми кнопку или напиши сообщение — я отвечу ✍️"
        ),
        reply_markup=get_main_keyboard()
    )

@dp.callback_query(lambda c: c.data == "show_prices")
async def show_prices(callback):
    await callback.message.answer(
        "💼 Услуги и цены:\n\n"
        "• Telegram-бот-презентация — от 5 000 ₽\n"
        "• ИИ-бот с памятью — от 10 000 ₽\n"
        "• Кастомный ассистент — от 25 000 ₽\n\n"
        "Все боты запускаются под ключ и сразу работают"
    )

@dp.callback_query(lambda c: c.data == "show_usage")
async def show_usage(callback):
    await callback.message.answer(
        "📍 Где применяется:\n\n"
        "• Продажи и заявки 24/7\n"
        "• Презентация бизнеса\n"
        "• Общение с клиентами\n"
        "• Быстрый запуск без сайта\n"
        "• Как помощник, визитка или витрина"
    )

@dp.callback_query(lambda c: c.data == "leave_request")
async def leave_request(callback):
    await callback.message.answer(
        "Оставь сообщение, что ты хочешь от бота, и я передам это разработчику 💬"
    )

@dp.callback_query(lambda c: c.data == "just_chat")
async def just_chat(callback):
    await callback.message.answer(
        "Напиши вопрос или сообщение — я с радостью отвечу! 😊"
    )

@dp.message(F.text)
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Пожалуйста, сформулируй понятнее 🙏")
        return
    reply = await generate_response(message.from_user.id, message.text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
