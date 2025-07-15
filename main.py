import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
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
    if not any(c.isalpha() for c in text):
        return True
    if len(text) < 2:
        return True
    if text in ["цук", "йцук", "sdf", "dfg", "ааа", "ффф", "test", "тест", "123", "dfgh", "ывы", "qwe"]:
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

@dp.message(CommandStart())
async def cmd_start(message: Message):
    caption = (
        "<b>Привет! Я SmartCloser 🤖</b>\n\n"
        "• Продаю и отвечаю 24/7 🧲\n"
        "• Помогаю пользователям и развлекаю 🌟\n"
        "• Автоматизирую заявки и общение 🌀\n"
        "• Сам объясняю зачем нужен — ведь я такой 😎\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    photo_path = "images/photo1.jpg"
    await message.answer_photo(photo=open(photo_path, "rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback):
    await callback.message.answer(
        "<b>Цены и услуги:</b>\n"
        "• Бот-презентация — от <b>5 000 ₽</b>\n"
        "• Бот с AI-ассистентом — от <b>10 000 ₽</b>\n"
        "• Умный бот с рассылкой/заявками — от <b>15 000 ₽</b>\n"
        "• Индивидуальные решения — от <b>30 000 ₽</b>\n\n"
        "💡 Всё обсуждаемо. Спросите — подскажу!"
    )

@dp.callback_query(F.data == "show_usage")
async def show_usage(callback):
    await callback.message.answer(
        "<b>Где применяются:</b>\n"
        "• Продажи и заявки 24/7\n"
        "• Презентации товаров и услуг\n"
        "• Онлайн-консультации\n"
        "• Автоворонки и обучение\n"
        "• Поддержка клиентов\n"
        "• Уникальные кейсы и развлечения"
    )

@dp.callback_query(F.data == "leave_request")
async def leave_request(callback):
    await callback.message.answer("✍️ Напиши, что ты хочешь от бота, и я передам это разработчику")

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback):
    await callback.message.answer("🗨 Напиши любой вопрос или фразу, и я отвечу!")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Попробуй задать вопрос или напиши подробнее 🙌")
        return

    user_id = message.from_user.id
    user_sessions.setdefault(user_id, [])
    user_sessions[user_id].append({"role": "user", "content": message.text})

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай кратко, понятно, без пафоса, с заботой."},
            *user_sessions[user_id]
        ],
        temperature=0.7
    )

    reply = response.choices[0].message.content.strip()
    user_sessions[user_id].append({"role": "assistant", "content": reply})
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)
