import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

user_data = {}

FILTER_WORDS = {"алло", "хей", "как дела", "?", "!"}

START_IMAGE_PATH = "images/photo1.jpg"
START_TEXT = (
    "<b>👋 Привет!</b>\n\n"
    "Я Telegram-бот-презентация, который собирает заявки и рассказывает о боте.\n\n"
    "📌 Просто по шагам опиши, что тебе нужно:\n"
    "1. Кто ты?\n"
    "2. Чем занимаешься?\n"
    "3. Что хочешь, чтобы бот делал?\n"
    "4. Есть ли фото/текст или сайт?\n"
    "5. Нужен ли ИИ-ответчик?\n"
    "6. Примерный бюджет (по договорённости)\n\n"
    "✍️ Пиши каждый пункт отдельно — я соберу и передам!"
)


@dp.message(F.text)
async def handle_message(message: Message):
    text = message.text.strip().lower()

    # Фильтр мусора
    if text in FILTER_WORDS or len(text) < 3:
        await message.answer("✍️ Напиши, пожалуйста, подробнее — по пунктам, как в инструкции выше.")
        return

    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = []

    user_data[user_id].append(message.text)

    if len(user_data[user_id]) >= 6:
        application = "\n".join(
            [f"{i+1}. {line}" for i, line in enumerate(user_data[user_id])]
        )
        text = f"📩 Новая заявка от @{message.from_user.username or 'без username'}:\n{application}"

        # Отправка заявки тебе
        await bot.send_message(OWNER_ID, text)

        await message.answer("✅ Спасибо! Я передал заявку. Мы свяжемся с тобой!")
        user_data[user_id] = []  # очищаем данные после отправки
    else:
        await message.answer("📝 Отлично, жду следующий пункт!")


@dp.message(F.text == "/start")
async def start(message: Message):
    with open(START_IMAGE_PATH, "rb") as photo:
        await message.answer_photo(photo=photo, caption=START_TEXT)


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
