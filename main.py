import logging
import os
import re
import asyncio

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
import openai

# --- Конфиг ---
BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# 🧠 Память пользователя: хранит до 10 последних пар сообщений
user_history: dict[int, list[dict]] = {}

def add_to_history(user_id: int, role: str, text: str):
    session = user_history.setdefault(user_id, [])
    session.append({"role": role, "content": text})
    if len(session) > 20:  # максимум 20 элементов (10 запрос + 10 ответов)
        user_history[user_id] = session[-20:]

# --- Фильтр мусора ---
def is_gibberish(text: str) -> bool:
    t = text.strip().lower()
    if not re.search(r"[а-яa-z]", t): return True
    if len(t) < 3: return True
    if re.fullmatch(r"[^\w\s]+", t): return True
    return False

# --- Генерация с ИИ ---
async def generate_response(user_id: int, text: str) -> str:
    add_to_history(user_id, "user", text)
    messages = [{"role": "system", "content": (
        "Ты умный, дружелюбный Telegram‑бот. "
        "Если пользователь пишет бессмыслицу или мусор — вежливо попроси уточнить. "
        "Отвечай коротко и понятно."
    )}] + user_history[user_id]

    resp = openai.ChatCompletion.create(model="gpt-3.5-turbo", messages=messages, temperature=0.7)
    reply = resp.choices[0].message.content.strip()
    add_to_history(user_id, "assistant", reply)
    return reply

# --- Главное меню ---
def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton("🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton("📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton("🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton("📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton("✉️ Написать разработчику", url="https://t.me/CMvorion1")]
    ])

# --- Обработчики ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    photo = "images/photo1.jpg"
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "• Продаю и отвечаю 24/7\n"
        "• Автоматизирую заявки и общение\n"
        "• Объясняю, зачем ты нужен — зато я такой 😎\n\n"
        "<i>Напиши сообщение или нажми кнопку ниже</i>"
    )
    await message.answer_photo(photo=open(photo,"rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def cb_prices(q):
    await q.message.answer("<b>Цены:</b>\n• Презентация — от 5 000 ₽\n• Бот с ИИ — от 10 000 ₽\n• Полный уникал — от 30 000 ₽")

@dp.callback_query(F.data == "show_usage")
async def cb_usage(q):
    await q.message.answer("<b>Применение:</b>\n• Продажи, заявки, чаты\n• Поддержка и обучение\n• Онлайн‑школы и рассылки")

@dp.callback_query(F.data == "just_chat")
async def cb_chat(q):
    await q.message.answer("🗣 Напиши что-нибудь — и я отвечу!")

@dp.callback_query(F.data == "leave_request")
async def cb_request(q):
    await q.message.answer("✍️ Опиши, что хочешь от бота — передам разработчику!")

@dp.message()
async def msg_handler(message: Message):
    text = message.text or ""
    if is_gibberish(text):
        await message.answer("Кажется, это что-то непонятное. Попробуй переформулировать 🙏")
        return
    reply = await generate_response(message.from_user.id, text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
