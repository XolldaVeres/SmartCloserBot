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
import openai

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

openai.api_key = OPENAI_API_KEY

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
    await message.answer_photo(
        photo="https://i.ibb.co/fQGY2MM/promo-cover.jpg",
        caption=start_text
    )

@dp.message(F.text.lower() == "готово")
async def handle_ready(message: Message):
    await message.answer("Отлично! Напиши, чем ты занимаешься и для чего нужен бот 💬")

chat_states = {}

@dp.message()
async def handle_message(message: Message):
    user_id = message.from_user.id
    text = message.text

    if user_i_
