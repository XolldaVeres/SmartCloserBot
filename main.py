import os
import re
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputFile
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from openai import OpenAI

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

user_sessions = {}

def is_gibberish(text: str) -> bool:
    text = text.strip().lower()
    if not re.search(r"[а-яa-z]", text):
        return True
    if len(text) < 2:
        return True
    if re.fullmatch(r"[^\w\s]+", text):
        return True
    if text in ["цук", "йцук", "sdf", "dfg", "ааа", "ффф", "test", "тест", "123", "dfgh", "ывы", "ава", "qwe"]:
        return True
    return False

def get_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/CMvorion1")]
    ])

async def generate_response(user_id: int, message_text: str) -> str:
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": message_text})

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай кратко, понятно, без пафоса, с заботой."},
            *session
        ],
        temperature=0.7
    )

    reply = response.choices[0].message.content.strip()
    user_sessions[user_id] = session + [{"role": "assistant", "content": reply}]
    return reply

@dp.message(CommandStart())
async def start_cmd(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "• Продаю и отвечаю 24/7 🧲\n"
        "• Помогаю пользователям и развлекаю 🌟\n"
        "• Автоматизирую заявки и общение 🌀\n"
        "• Сам объясняю зачем нужен — ведь я такой 😎\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    await message.answer_photo(photo=InputFile(photo_path), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback_query: CallbackQuery):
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
async def show_usage(callback_query: CallbackQuery):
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
async def leave_request(callback_query: CallbackQuery):
    await callback_query.message.answer("✍️ Напиши, что ты хочешь от бота, и я передам это разработчику")

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback_query: CallbackQuery):
    await callback_query.message.answer("🗨 Напиши любой вопрос или фразу, и я отвечу!")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Попробуй задать вопрос или напиши подробнее 🙌")
        return
    reply = await generate_response(message.from_user.id, message.text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
