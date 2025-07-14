import logging
import os
import re
import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from openai import OpenAI

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

user_sessions = {}

# Проверка на мусор
def is_gibberish(text):
    return len(text) < 3 or re.fullmatch(r"[^\wа-яА-Я]+", text)

# Память + OpenAI ответ
async def generate_response(user_id, message_text):
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": message_text})
    session = session[-8:]
    user_sessions[user_id] = session

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай кратко, понятно, без пафоса, с заботой."},
            *session
        ],
        temperature=0.7
    )
    reply = response.choices[0].message.content
    user_sessions[user_id].append({"role": "assistant", "content": reply})
    return reply

# Клавиатура
def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/your_username")]
    ])

@dp.message(CommandStart())
async def start_cmd(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "Я представляю умнейших Telegram-ботов, которые:\n"
        "• Продают и отвечают 24/7 🧲\n"
        "• Помогают пользователям и развлекают 🌟\n"
        "• Автоматизируют заявки и общение 🌀\n"
        "• Сами объясняют зачем они нужны — ведь я такой 😎\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    await message.answer_photo(photo=open(photo_path, "rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback_query):
    text = (
        "<b>Цены и услуги:</b>\n"
        "• Бот-презентация — от <b>5 000 ₽</b>\n"
        "• Бот с AI-ассистентом — от <b>10 000 ₽</b>\n"
        "• Умный бот с рассылкой/заявками — от <b>15 000 ₽</b>\n"
        "• Индивидуальные решения — от <b>30 000 ₽</b>\n\n"
        "💡 Всё обсуждаемо. Спросите — подскажу!"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "show_usage")
async def show_usage(callback_query):
    text = (
        "<b>Где применяются:</b>\n"
        "• Продажи и заявки 24/7\n"
        "• Онлайн-школы и консультации\n"
        "• Презентация бизнеса\n"
        "• Автоответы в чатах\n"
        "• Маркетинг и сбор контактов"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "leave_request")
async def leave_request(callback_query):
    await callback_query.message.answer("✍️ Напиши, что ты хочешь от бота, и я передам это разработчику")

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback_query):
    await callback_query.message.answer("🗨 Напиши любой вопрос или фразу, и я отвечу!")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Попробуй задать вопрос или напиши подробнее 🙌")
        return

    reply = await generate_response(message.from_user.id, message.text)
    await message.answer(reply)

# Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
