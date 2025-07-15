import logging
import os
import re
import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
import openai

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

user_sessions = {}

# --- УМНАЯ ЗАЩИТА ---
def is_gibberish(text: str) -> bool:
    text = text.strip().lower()
    if not re.search(r"[а-яa-z]", text):
        return True
    if len(text) < 3:
        return True
    if re.fullmatch(r"[^\w\s]+", text):
        return True
    return False

# --- ИИ-обработка ---
async def generate_response(user_id, text):
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": text})

    messages = [
        {"role": "system", "content": "Ты умный и доброжелательный Telegram-бот. Если пользователь пишет бессмыслицу, мягко попроси уточнить. Отвечай кратко и понятно."},
        *session
    ]

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=messages,
        temperature=0.7
    )

    reply = response.choices[0].message.content.strip()
    session.append({"role": "assistant", "content": reply})
    user_sessions[user_id] = session
    return reply

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/CMvorion1")]
    ])

@dp.message(CommandStart())
async def start_cmd(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "• Продаю и отвечаю 24/7\n"
        "• Автоматизирую заявки и общение\n"
        "• Объясняю, зачем ты нужен — ведь я такой 😎\n\n"
        "<i>Напиши сообщение или нажми кнопку</i>"
    )
    await message.answer_photo(photo=open(photo_path, "rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback_query):
    await callback_query.message.answer(
        "<b>Цены и услуги:</b>\n• Бот — от 5 000 ₽\n• С ИИ — от 10 000 ₽\n• Уникальный — от 30 000 ₽"
    )

@dp.callback_query(F.data == "show_usage")
async def show_usage(callback_query):
    await callback_query.message.answer(
        "<b>Применение:</b>\n• Продажи, заявки, чаты\n• Онлайн-школы\n• Поддержка и консультации"
    )

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback_query):
    await callback_query.message.answer("Напиши что-нибудь — и я отвечу! 🤖")

@dp.callback_query(F.data == "leave_request")
async def leave_request(callback_query):
    await callback_query.message.answer("✍️ Напиши, что хочешь от бота — и я передам это разработчику!")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Попробуй переформулировать 🙌")
        return
    reply = await generate_response(message.from_user.id, message.text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
