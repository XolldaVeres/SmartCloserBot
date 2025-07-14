import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
import openai

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

user_data = {}

# КНОПКИ
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔍 Что умеет бот?", callback_data="about")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="apply")],
    [InlineKeyboardButton(text="📷 Примеры и кейсы", callback_data="examples")],
    [InlineKeyboardButton(text="📞 Связаться с нами", url="https://t.me/CVmorion")]
])

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=photo,
            caption=(
                f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
                f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
                f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
                f"Если не знаешь, что писать — я подскажу 🧠"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer(
            f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
            f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
            f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
            f"Если не знаешь, что писать — я подскажу 🧠",
            reply_markup=keyboard
        )

@dp.callback_query(F.data == "about")
