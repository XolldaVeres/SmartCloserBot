import logging
import os
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.filters import CommandStart
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")  # Укажи свой Telegram ID в Railway

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

user_states = {}

WELCOME_TEXT = (
    "Привет! 👋\n\n"
    "Я помогу тебе собрать <b>заявку от клиента</b> и красиво её оформить.\n"
    "Просто отвечай по шагам — и всё сам сделаю.\n\n"
    "Если не знаешь, что написать — я подскажу 🧠\n"
    "Напиши <b>готово</b>, чтобы начать."
)

STEP_HINTS = [
    "1. ✍️ Чем ты занимаешься? (Например: «Принимаю квартиры у застройщика»)",
    "2. 🎯 Что ты хочешь от бота? (Например: «Показывал примеры, принимал заявки»)",
    "3. 💡 Что для тебя главное? (Например: «Доверие, простота, скорость»)",
    "4. 📸 Есть ли у тебя фото, видео или текст? Напиши — «да» или «нет»",
    "5. 🤖 Хочешь, чтобы бот с ИИ помогал отвечать? Напиши — «да» или «нет»",
    "6. 💸 Бюджет? Или сколько ты готов потратить?"
]

@dp.message(CommandStart())
async def start(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    await message.answer_photo(photo, caption=WELCOME_TEXT)
    user_states[message.from_user.id] = []
    await message.answer(STEP_HINTS[0])

@dp.message(F.text)
async def collect(message: Message):
    user_id = message.from_user.id
    if user_id not in user_states:
        user_states[user_id] = []

    user_states[user_id].append(message.text)

    current_step = len(user_states[user_id])

    if current_step < len(STEP_HINTS):
        await message.answer(STEP_HINTS[current_step])
    else:
        data = user_states[user_id]
        text = f"📩 <b>Новая заявка от @{message.from_user.username}:</b>\n"
        for i, answer in enumerate(data, 1):
            text += f"{i}. {answer}\n"

        owner_id = int(OWNER_ID) if OWNER_ID else message.from_user.id
        await bot.send_message(owner_id, text)
        await message.answer("Спасибо! Я передал заявку. Мы свяжемся с тобой 📬")
        user_states[user_id] = []

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
