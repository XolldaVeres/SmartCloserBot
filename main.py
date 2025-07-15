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
MEMORY_FILE = "memory.json"

openai.api_key = OPENAI_API_KEY

dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

# Загружаем память
if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        memory = json.load(f)
else:
    memory = {}

def save_memory():
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

# ИИ-обработка текста
async def process_text_with_openai(user_id: int, text: str) -> str:
    prompt = f"""
Пользователь написал:
"{text}"

Если сообщение короткое или бессмысленное — верни "❌ Неразборчивое сообщение".
Иначе преврати это в заявку: выгоды, CRM, голосовые, автоматизация, ИИ, цена 5к–300к₽, эмоции.
Контекст предыдущих сообщений: {memory.get(str(user_id), '')}
"""
    try:
        resp = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.9,
        )
        out = resp.choices[0].message.content.strip()
        memory.setdefault(str(user_id), "")
        memory[str(user_id)] += "\nUser: " + text + "\nBot: " + out
        save_memory()
        return out
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка обработки, попробуйте позже."

# /start команда
@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton("🤖 Заказать бота", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton("💬 Связаться", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton("📦 Портфолио", url="https://kwork.ru/user/vasyaosipov02")],
        [InlineKeyboardButton("📊 Что умеет бот?", callback_data="features")],
        [InlineKeyboardButton("📞 Голосовая консультация", callback_data="voice")],
    ])
    caption = (
        "<b>🔥 Telegram-боты под ключ</b>\n\n"
        "Автоматизируй продажи, заявки, консультации.\n"
        "ИИ, CRM, оплата, голос, рассылки.\n\n"
        "💰 От 5 000₽ до 300 000₽"
    )
    photo = InputFile(path="images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

# Обработка сообщений
@dp.message()
async def cmd_message(message: Message):
    text = message.text or ""
    if len(text.strip()) < 30:
        return await message.answer("⚠️ Пиши поподробнее, пожалуйста.")
    reply = await process_text_with_openai(message.from_user.id, text)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton("✅ Заказать", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton("💬 Менеджер", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton("🎥 Портфолио", url="https://kwork.ru/user/vasyaosipov02")],
        [InlineKeyboardButton("📞 Голосом", callback_data="voice")],
        [InlineKeyboardButton("📍 Подробнее", callback_data="features")],
    ])
    photo = InputFile(path="images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=reply, reply_markup=keyboard)

# Обработчики callback
@dp.callback_query(lambda c: c.data == "features")
async def cb_features(cb: types.CallbackQuery):
    text = (
        "📊 <b>Что умеет бот:</b>\n"
        "• Сбор и фильтрация заявок\n"
        "• ИИ-презентации\n"
        "• CRM + автоответ\n"
        "• Рассылки, голос, логика\n"
        "• Оплата и подписки\n"
        "• Интеграции с сайтами, CRM, 1С"
    )
    await cb.message.answer(text, parse_mode=ParseMode.HTML)
    await cb.answer()

@dp.callback_query(lambda c: c.data == "voice")
async def cb_voice(cb: types.CallbackQuery):
    await cb.message.answer("📞 Напиши здесь или менеджеру — подключим голосовую консультацию.")
    await cb.answer()

# Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.set_my_commands([BotCommand("start", "🔄 Перезапустить бота")])
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
