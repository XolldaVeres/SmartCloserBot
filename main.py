import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, CallbackQuery, FSInputFile,
    InlineKeyboardButton, InlineKeyboardMarkup,
    InputMediaPhoto
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

if not os.path.exists("memory.json"):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    with open("memory.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def is_meaningless(text: str) -> bool:
    trash = "asdfйцуфывждлорпхзячсмитбюёqwertyuioplkjhgfdsazxcvbnm"
    clean = ''.join(c for c in text.lower() if c.isalpha())
    return len(clean) < 3 or all(c in trash for c in clean)

start_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="order")],
        [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
        [InlineKeyboardButton(text="💬 Отзывы", callback_data="feedback")]
    ]
)

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    user_data = memory.get(user_id, {})
    user_data["name"] = user_data.get("name") or message.from_user.first_name
    memory[user_id] = user_data
    save_memory(memory)

    photo = FSInputFile("images/photo2.jpg")
    caption = "Добро пожаловать, босс 😎\n\nЯ Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать"
    await message.answer_photo(photo, caption=caption, reply_markup=start_keyboard)

@dp.callback_query(F.data == "feedback")
async def show_reviews(callback: CallbackQuery):
    media = [
        InputMediaPhoto(media=FSInputFile(f"images/reviews/phot{i}.jpg"))
        for i in range(1, 7)
    ]
    await callback.message.answer_media_group(media)

@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    await callback.message.answer("📌 <b>Частые вопросы</b>\n\n— <i>Что ты умеешь?</i>\nЯ умею презентовать, собирать заявки, отвечать на вопросы, помогать с продажами и просто поддерживать диалог.\n\n— <i>Ты живая?</i>\nЯ — искусственный интеллект, но стараюсь быть человечной и полезной 😊")

@dp.callback_query(F.data == "order")
async def order_handler(callback: CallbackQuery):
    await callback.message.answer("📩 Давайте оформим заявку. Напишите:\n\n— Имя\n— Что нужно сделать (бот, сайт, презентация...)\n— Бюджет\n— Сроки\n— Контакт (телеграм, почта и т.п.)\n— Фото/ссылки (если есть)")

@dp.message()
async def ai_handler(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    user_data = memory.get(user_id, {})
    name = user_data.get("name") or message.from_user.first_name
    memory[user_id] = user_data
    save_memory(memory)

    if is_meaningless(message.text):
        await message.reply("⚡ Я всё ещё учусь. Можете задать вопрос по-другому или нажмите /start для меню.")
        return

    prompt = [
        {"role": "system", "content": f"Ты — Элиан, Telegram-ассистентка. Говори с пользователем дружелюбно, уважительно. Он для тебя — босс. Отвечай тепло, умно, коротко, без воды. Помни, его имя: {name}."},
        {"role": "user", "content": message.text}
    ]

    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=prompt,
            temperature=0.7,
            max_tokens=500
        )
        reply = response.choices[0].message.content.strip()
        await message.answer(reply)
    except Exception as e:
        logging.error(f"OpenAI error: {e}")
        await message.answer("⚠️ Произошла ошибка. Попробуйте ещё раз позже.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(dp.start_polling(bot))
