import os
import logging
import json
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import openai

# локальное .env только если не на Railway (RAILWAY_ENVIRONMENT не задана)
if os.getenv("RAILWAY_ENVIRONMENT") is None:
    from dotenv import load_dotenv
    load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MEMORY_FILE = os.getenv("MEMORY_FILE", "memory.json")

openai.api_key = OPENAI_API_KEY

# Dispatcher и Bot
dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

# Загрузка/сохранение памяти диалогов
if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        memory = json.load(f)
else:
    memory = {}

def save_memory():
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

# Функция OpenAI для фильтрации + расширения
async def process_text_with_openai(user_id: int, text: str) -> str:
    prompt = f"""
Ты — дорогой Telegram-продажник с CRM, голосовыми функциями и ценой до 300 000₽.
Помни контекст от пользователя {user_id}:
"{memory.get(str(user_id), '')}"

Задача:
1. Если это спам, случайный набор букв, короткое (<30 символов) или бессмысленное — напиши "❌ Неразборчивое сообщение".
2. Иначе — расширь: красиво, убедительно, добавь выгоды, цену 300k, CRM, голосовые, эмоции.
"""

    try:
        resp = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role":"user","content":prompt}],
            max_tokens=500,
            temperature=0.8,
        )
        text_out = resp.choices[0].message.content.strip()
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка при обработке."

    # Обновляем память
    memory[str(user_id)] = memory.get(str(user_id), "") + "\nUser: " + text + "\nBot: " + text_out
    save_memory()

    return text_out

@dp.message()
async def handler(message: Message):
    user_id = message.from_user.id
    text = message.text or ""
    if len(text) < 30:
        await message.answer("⚠️ Слишком короткое сообщение. Напишите более подробно, пожалуйста.")
        return

    answer = await process_text_with_openai(user_id, text)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 Голосовая консультация", callback_data="voice_call")],
        [InlineKeyboardButton(text="💬 Связаться", url="https://t.me/your_manager_username")],
        [InlineKeyboardButton(text="🤖 Заказать дорого", url="https://t.me/your_bot_username")],
    ])

    photo_url = "https://telegra.ph/file/31c644d9f2f15c389a9d3.jpg"
    caption = (
        f"<b>🔥 Premium Telegram-бот + CRM + Голосовые функции</b>\n\n"
        f"{answer}\n\n"
        f"💎 Стоимость: до 300 000 ₽ под ключ"
    )

    try:
        await message.answer_photo(photo=photo_url, caption=caption, reply_markup=keyboard)
    except:
        await message.answer(answer, reply_markup=keyboard)

@dp.callback_query(lambda c: c.data == "voice_call")
async def voice_call_cb(q: types.CallbackQuery):
    await q.answer()
    await bot.send_message(q.from_user.id, "📞 Скоро подключим голосовые консультации! Остались вопросы — напишите.")

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
