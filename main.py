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
ADMIN_ID = int(os.getenv("OWNER_ID", "0"))

openai.api_key = OPENAI_API_KEY
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# 🧠 Память пользователя
user_history: dict[int, list[dict]] = {}

def add_to_history(user_id: int, role: str, text: str):
    session = user_history.setdefault(user_id, [])
    session.append({"role": role, "content": text})
    if len(session) > 20:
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
        "Ты умный Telegram-бот. Отвечай ясно, по делу, доброжелательно. "
        "Если пользователь пишет мусор — мягко попроси переформулировать."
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
        "• Объясняю, зачем ты нужен — ведь я такой 😎\n\n"
        "<i>Напиши сообщение или нажми кнопку ниже</i>"
    )
    await message.answer_photo(photo=open(photo,"rb"), caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def cb_prices(q):
    await q.message.answer("<b>Цены:</b>\n• Презентация — от 5 000 ₽\n• Бот с ИИ — от 10 000 ₽\n• Полный уникал — от 30 000 ₽")

@dp.callback_query(F.data == "show_usage")
async def cb_usage(q):
    await q.message.answer("<b>Применение:</b>\n• Продажи, заявки, чаты\n• Поддержка и обучение\n• Онлайн‑школы и рассылки")

@dp.callback_query(F.data == "leave_request")
async def cb_request(callback_query):
    await callback_query.message.answer(
        "✍️ Напиши, что ты хочешь от бота.\n\n"
        "Например:\n"
        "• Бот с ИИ и голосом\n"
        "• Автоматизация заявок и рассылка\n"
        "• CRM-связка + Telegram\n\n"
        "📌 Я передам всё разработчику."
    )

@dp.message(F.text.regexp("бот|заявка|цель|нужно|хочу|привет|создать|telegram"))
async def handle_lead_message(message: Message):
    user = message.from_user
    text = f"📨 <b>Заявка от @{user.username or user.first_name}</b>\n\n{message.text}"
    if ADMIN_ID > 0:
        try:
            await bot.send_message(chat_id=ADMIN_ID, text=text)
            await message.answer("✅ Спасибо! Заявка отправлена разработчику.")
        except:
            await message.answer("❗ Не удалось отправить заявку. Попробуй позже.")
    else:
        await message.answer("⚠️ Не настроен ADMIN_ID. Заявка не отправлена.")

@dp.message()
async def msg_handler(message: Message):
    text = message.text or ""
    if is_gibberish(text):
        await message.answer("Кажется, это что-то непонятное. Попробуй переформулировать 🙌")
        return
    reply = await generate_response(message.from_user.id, text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
