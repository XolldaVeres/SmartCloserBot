import logging
import re
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from openai import OpenAI
import asyncio
import os

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

user_sessions = {}

# 💬 Ответ от OpenAI
async def generate_response(user_id, message_text):
    session = user_sessions.get(user_id, [])
    session.append({"role": "user", "content": message_text})
    session = session[-8:]
    user_sessions[user_id] = session

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай кратко, понятно, по-дружески. Если сообщение — мусор или бессмыслица, мягко попроси переформулировать."},
            *session
        ],
        temperature=0.7
    )
    reply = response.choices[0].message.content
    user_sessions[user_id].append({"role": "assistant", "content": reply})
    return reply

# 🧹 Проверка на мусор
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

# 🔘 Кнопки
def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="usage")],
        [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="talk")],
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="lead")],
        [InlineKeyboardButton(text="👨‍💻 Написать разработчику", url="https://t.me/CMvorion1")]
    ])

@dp.message(CommandStart())
async def start_cmd(message: Message):
    text = (
        "<b>Привет! Я SmartCloser 🤖</b>\n\n"
        "Я представляю умнейших Telegram-ботов, которые:\n"
        "• Продают и отвечают 24/7 🛍️\n"
        "• Помогают пользователю и развлекают 🌟\n"
        "• Автоматизируют заявки и общение ⚙️\n"
        "• Сами объясняют, зачем они нужны — ведь я такой 😎\n\n"
        "Нажми кнопку или напиши сообщение — я отвечу ✍️"
    )
    await message.answer(text, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "prices")
async def show_prices(callback):
    await callback.message.answer("💰 <b>Цены и услуги</b>\n\n• Базовый бот — от 10 000 ₽\n• С ИИ — от 30 000 ₽\n• Уникальный под ключ — до 300 000 ₽\n\nВсё зависит от задач. Просто напиши, и я помогу!")

@dp.callback_query(F.data == "usage")
async def show_usage(callback):
    await callback.message.answer(
        "📍 <b>Где применяются такие боты:</b>\n\n"
        "• Продажи и заявки 24/7\n"
        "• Презентации товаров и услуг\n"
        "• Онлайн-консультации\n"
        "• Автоворонки и обучение\n"
        "• Поддержка клиентов\n"
        "• Уникальные кейсы и развлечения"
    )

@dp.callback_query(F.data == "lead")
async def leave_request(callback):
    await callback.message.answer("📨 Напиши, что ты хочешь от бота, и я передам это разработчику!")

@dp.callback_query(F.data == "talk")
async def just_chat(callback):
    await callback.message.answer("Конечно, просто напиши, и я поддержу беседу 😊")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("Кажется, это что-то непонятное. Попробуй переформулировать 🙏")
        return
    response = await generate_response(message.from_user.id, message.text)
    await message.answer(response)

# 🔁 Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
