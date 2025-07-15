import os
import logging
import re
import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
openai_client = OpenAI(api_key=OPENAI_API_KEY)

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

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/CMvorion1")]
    ])

async def generate_response(user_id, message_text):
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": message_text})

    response = openai_client.chat.completions.create(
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
    text = "<b>Привет! Я SmartCloser 🤖</b>\n\n"
    photo_path = "images/photo1.jpg"
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "• Продают и отвечают 24/7 🧲\n"
        "• Помогают пользователям и развлекают 🌟\n"
        "• Автоматизируют заявки и общение 🌀\n"
        "• Сами объясняют зачем они нужны — ведь я такой 😎\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    await message.answer(text, reply_markup=get_main_keyboard())
    with open(photo_path, "rb") as photo:
        await message.answer_photo(photo=photo, caption=caption, reply_markup=get_main_keyboard())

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
        "• Презентации товаров и услуг\n"
        "• Онлайн-консультации\n"
        "• Автоворонки и обучение\n"
        "• Поддержка клиентов\n"
        "• Онлайн-школы, автоответы, маркетинг"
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

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
