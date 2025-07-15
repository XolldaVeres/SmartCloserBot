import os
import json
import logging
import asyncio
from pathlib import Path
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    BotCommand,
    InputFile,
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import openai

# .env только локально
if os.getenv("RAILWAY_ENVIRONMENT") is None:
    from dotenv import load_dotenv
    load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MEMORY_FILE = os.getenv("MEMORY_FILE", "memory.json")

openai.api_key = OPENAI_API_KEY

dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

# Память
if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        memory = json.load(f)
else:
    memory = {}

def save_memory():
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

# OpenAI генерация
async def process_text_with_openai(user_id: int, text: str) -> str:
    prompt = f"""
Пользователь написал:

"{text}"

Если сообщение короткое, бессмысленное или набор букв — верни "❌ Неразборчивое сообщение".
Если норм — перепиши красиво, как заявку на заказ Telegram-бота. Укажи выгоды: CRM, голосовые, автоматизация, ИИ, от 5к до 300к₽. Добавь эмоции и презентацию.

Контекст: {memory.get(str(user_id), '')}
"""
    try:
        resp = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.9,
        )
        text_out = resp.choices[0].message.content.strip()
        memory[str(user_id)] = memory.get(str(user_id), "") + "\n" + text
        save_memory()
        return text_out
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка обработки. Попробуйте позже."

# /start
@dp.message(F.text == "/start")
async def start_cmd(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 Заказать бота", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="💬 Связаться", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="📦 Портфолио", url="https://kwork.ru/user/vasyaosipov02")],
        [InlineKeyboardButton(text="📊 Что умеет бот?", callback_data="features")],
        [InlineKeyboardButton(text="📞 Голосовая консультация", callback_data="voice")],
    ])

    caption = (
        "<b>🔥 Telegram-боты под ключ</b>\n\n"
        "Автоматизируй продажи, заявки, консультации.\n"
        "Встроенный ИИ, CRM, оплата, голос, рассылки.\n\n"
        "💰 Цена от 5 000₽ до 300 000₽\n"
        "🧠 Умные и эффективные решения под твой бизнес!"
    )

    photo = InputFile(path="images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

# Генерация заявки
@dp.message()
async def handle_request(message: Message):
    text = message.text or ""
    if len(text.strip()) < 30:
        await message.answer("⚠️ Слишком короткое сообщение. Напишите подробнее, что вам нужно.")
        return

    reply = await process_text_with_openai(message.from_user.id, text)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Заказать", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="💬 Менеджер", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="🎥 Портфолио", url="https://kwork.ru/user/vasyaosipov02")],
        [InlineKeyboardButton(text="📞 Голосом", callback_data="voice")],
        [InlineKeyboardButton(text="📍 Подробнее", callback_data="features")],
    ])

    try:
        photo = InputFile(path="images/photo1.jpg")
        await message.answer_photo(photo=photo, caption=reply, reply_markup=keyboard)
    except:
        await message.answer(reply, reply_markup=keyboard)

# Функции
@dp.callback_query(lambda c: c.data == "features")
async def features_cb(cb: types.CallbackQuery):
    await cb.message.answer(
        "📊 <b>Что умеет бот:</b>\n\n"
        "— Сбор и фильтрация заявок\n"
        "— ИИ-презентация + генерация\n"
        "— CRM-система и автоответы\n"
        "— Рассылки, голосовые, логика\n"
        "— Подключение оплаты, подписки\n"
        "— Интеграции с сайтом, CRM, 1С\n",
        parse_mode=ParseMode.HTML
    )
    await cb.answer()

# Голос
@dp.callback_query(lambda c: c.data == "voice")
async def voice_cb(cb: types.CallbackQuery):
    await cb.message.answer("📞 Мы подключаем голосовую консультацию. Напишите менеджеру, чтобы договориться.")
    await cb.answer()

# Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.set_my_commands([
        BotCommand(command="start", description="🔄 Перезапустить бота"),
    ])
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
