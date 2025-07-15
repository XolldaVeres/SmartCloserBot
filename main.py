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

# Инициализация
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)  # если используется openai-py 0.27+

user_sessions = {}

def is_gibberish(text):
    text = text.strip().lower()
    if not re.search(r'[а-яa-z]', text):
        return True
    if len(text) < 2:
        return True
    if re.fullmatch(r'[^\w\s]+', text):
        return True
    if text in ["цук", "йцук", "sdf", "dfg", "ааа", "ффф", "test", "тест", "123", "dfgh", "ывы", "ава", "qwe"]:
        return True
    return False

async def generate_response(user_id, message_text):
    session = user_sessions.setdefault(user_id, [])
    session.append({"role": "user", "content": message_text})
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты тёплый бот... кратко, по-дружески."},
            *session
        ],
        temperature=0.7
    )
    reply = response.choices[0].message.content
    session.append({"role": "assistant", "content": reply})
    return reply

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="usage")],
        [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="talk")],
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="lead")],
        [InlineKeyboardButton(text="👨‍💻 Написать разработчику", url="https://t.me/CMvorion1")],
    ])

@dp.message(CommandStart())
async def start_cmd(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "<b>Привет! Я SmartCloser 🤖</b>\n\n"
        "Я представляю умнейших Telegram-ботов, которые:\n"
        "• Продают и отвечают 24/7 🛍️\n"
        "• Помогают пользователю и развлекают 🌟\n"
        "• Автоматизируют заявки и общение ⚙️\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    await message.answer_photo(photo=open(photo_path, "rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "prices")
async def cb_prices(cq):
    await cq.message.answer("💰 <b>Цены и услуги</b>…")
    await cq.answer()

@dp.callback_query(F.data == "usage")
async def cb_usage(cq):
    await cq.message.answer("📍 <b>Где применяются такие боты:</b>…")
    await cq.answer()

@dp.callback_query(F.data == "lead")
async def cb_lead(cq):
    await cq.message.answer("📨 Напиши, что ты хочешь от бота…")
    await cq.answer()

@dp.callback_query(F.data == "talk")
async def cb_talk(cq):
    await cq.message.answer("🗨 Напиши любой вопрос или фразу…")
    await cq.answer()

@dp.message()
async def handle_message(message: Message):
    text = message.text or ""
    if is_gibberish(text):
        await message.answer("Кажется, это непонятно. Попробуй уточнить 🙏")
        return
    reply = await generate_response(message.from_user.id, text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
