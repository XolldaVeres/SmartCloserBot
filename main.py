import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import F
from aiogram.utils.markdown import hbold
from aiogram.filters import CommandStart
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if OWNER_ID is None:
    raise ValueError("Переменная окружения OWNER_ID не установлена")
OWNER_ID = int(OWNER_ID)

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

client = OpenAI(api_key=OPENAI_API_KEY)

PROMPT = (
    "Ты — умный Telegram-бот-презентатор, который помогает клиенту просто и понятно оформить заявку.\n"
    "Собери у клиента всё, что нужно, чтобы создать для него Telegram-бота.\n"
    "Задавай вопросы последовательно, кратко, не пиши лишнего.\n"
    "Не пиши 'здравствуйте' несколько раз. Работай как ассистент.\n"
    "1. Спроси, чем занимается клиент и есть ли ссылка на сайт/страницу.\n"
    "2. Спроси, что должен уметь бот (например, отвечать, собирать заявки, вести рассылку).\n"
    "3. Спроси, что важно для бизнеса (контакт, доверие, скорость и т.д.).\n"
    "4. Собери медиа материалы: фото, видео, текст.\n"
    "5. Если нужно, напиши как ИИ-ассистент, и что он должен знать.\n"
    "6. Спроси примерный бюджет.\n"
    "Когда клиент всё ответит — отправь краткое резюме владельцу (OWNER_ID), как заявку.\n"
    "Не усложняй. Будь уверенным, вежливым и понятным."
)

start_text = """
👋 Привет! Я — бот-презентация. Помогу тебе собрать заявку на Telegram-бота.

Отвечай по шагам — и я всё сам оформлю.
Если не знаешь, что написать — я подскажу! 🧠
Напиши <b>готово</b>, чтобы начать.
"""

@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(start_text)

@dp.message(F.text.lower() == "готово")
async def handle_ready(message: Message):
    await message.answer("Отлично! Напиши, чем ты занимаешься и для чего нужен бот 💬")

chat_states = {}

@dp.message()
async def handle_message(message: Message):
    user_id = message.from_user.id
    text = message.text

    if user_id not in chat_states:
        chat_states[user_id] = []

    chat_states[user_id].append(text)

    if len(chat_states[user_id]) >= 6:
        summary = "\n".join([f"{i+1}. {msg}" for i, msg in enumerate(chat_states[user_id])])
        await bot.send_message(OWNER_ID, f"📩 Новая заявка от @{message.from_user.username or user_id}:\n{summary}")
        await message.answer("Спасибо! Я передал заявку. Мы свяжемся с тобой 💌")
        del chat_states[user_id]
    else:
        await message.answer("Отлично, пиши дальше ⤵️")

if __name__ == "__main__":
    import asyncio
    from aiogram import executor

    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
