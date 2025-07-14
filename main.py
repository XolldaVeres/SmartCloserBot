import os
import logging
import re
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.markdown import hbold
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", 0))

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

# --- КНОПКИ ---
def get_main_keyboard():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📌 Услуги и цены", callback_data="services")],
        [InlineKeyboardButton(text="📍 Где применяется бот?", callback_data="where")],
        [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    ])
    return kb

# --- ФИЛЬТР МУСОРА ---
def is_gibberish(text):
    # исправлено: корректный шаблон без конфликта кавычек
    allowed_pattern = r"^[a-zA-Zа-яА-Я0-9 .,!?…()\n\r\-+*%@:]+$"
    return not bool(re.match(allowed_pattern, text)) or len(text.strip()) < 2

# --- СТАРТ ---
@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer_photo(
        photo=types.FSInputFile("images/photo1.jpg"),
        caption=(
            "<b>🤖 Привет! Я SmartCloser — бот-презентация и ИИ-ассистент.</b>\n\n"
            "Показываю, как может выглядеть умный Telegram-бот, который сам:📣\n"
            "• презентует\n• продаёт\n• отвечает\n• запоминает\n• помогает 24/7\n\n"
            "<b>Идеален для бизнеса, услуг и презентаций</b>.\n\n"
            "Нажмите на кнопку ниже 👇"
        ),
        reply_markup=get_main_keyboard()
    )

# --- КНОПКИ ---
@dp.callback_query(F.data == "services")
async def cb_services(callback: types.CallbackQuery):
    await callback.message.answer(
        "💼 <b>Услуги и цены</b>\n\n"
        "• Бот-презентация: 5–10 тыс.₽\n"
        "• Бот с умным ассистентом: 20–50 тыс.₽\n"
        "• Кастомный бот под бизнес: от 100 тыс.₽\n\n"
        "⚙️ Подключаем OpenAI, память, кнопки, фильтры, голос и другое по запросу."
    )

@dp.callback_query(F.data == "where")
async def cb_where(callback: types.CallbackQuery):
    await callback.message.answer(
        "📍 <b>Где применяется бот?</b>\n\n"
        "• Продажа товаров и услуг\n"
        "• Частные салоны и школы\n"
        "• Франшизы\n"
        "• Недвижимость\n"
        "• Визитка эксперта или мастера\n"
        "• Рекламный инструмент и консультации\n\n"
        "А главное — работает сам 24/7, не устает и не теряет клиентов."
    )

@dp.callback_query(F.data == "chat")
async def cb_chat(callback: types.CallbackQuery):
    await callback.message.answer("✍️ Просто напишите мне сообщение — и я с радостью отвечу! 🧠")

# --- AI ОТВЕТ ---
@dp.message()
async def smart_reply(message: Message):
    if is_gibberish(message.text):
        return  # не отвечаем на мусор

    prompt = [
        {"role": "system", "content": (
            "Ты — умный Telegram-бот, тёплый, краткий и вежливый.\n"
            "Ты продаёшь себя как пример, объясняя зачем ты нужен.\n"
            "Говори интересно, без воды и пафоса, но убедительно.\n"
            "Добавляй, что ты умеешь сам презентовать услуги, собирать заявки, подсказывать.\n"
            "Говори как человек."
        )},
        {"role": "user", "content": message.text},
    ]

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=prompt,
            temperature=0.7
        )
        reply_text = response.choices[0].message.content.strip()
        if reply_text:
            await message.answer(reply_text)
    except Exception as e:
        logging.error(f"OpenAI error: {e}")
        await message.answer("⚠️ Ошибка при получении ответа. Попробуйте позже.")

# --- ЗАПУСК ---
if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
