from aiogram import Bot, Dispatcher, F, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.utils.markdown import hbold
from dotenv import load_dotenv
import os
import openai
import asyncio

# Загрузка переменных из .env
load_dotenv()
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))

# OpenAI
openai.api_key = OPENAI_API_KEY

# Базовые настройки бота
bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

# Кнопки
main_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
main_keyboard.add(
    KeyboardButton("📦 Услуги и цены"),
    KeyboardButton("📍 Где применяется"),
    KeyboardButton("🗨️ Просто пообщаться")
)

# Промт + память
SYSTEM_PROMPT = "Ты — доброжелательный, умный Telegram-бот–ассистент, который ведёт тёплую, но краткую беседу без воды, помогает клиенту понять, зачем нужен Telegram-бот. Ты рассказываешь, чем можешь быть полезен, не навязываешь, но подталкиваешь к заказу, будто это очевидно. Не говори 'я — бот', просто веди беседу, как ассистент с опытом."
chat_memory = {}

# AI-фильтр бессмысленных сообщений
async def is_message_suspicious_ai(message: str) -> bool:
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты помощник, который определяет, является ли сообщение бессмысленным или случайным набором символов. Отвечай только 'Да' или 'Нет'."},
                {"role": "user", "content": f"Это сообщение бессмысленное или набор случайных символов? '{message}'"}
            ],
            temperature=0.1,
            max_tokens=5
        )
        reply = response.choices[0].message.content.strip().lower()
        return "да" in reply
    except Exception as e:
        print("AI-фильтр не сработал:", e)
        return False

# /start
@dp.message(F.text == "/start")
async def start_handler(message: types.Message):
    path = "images/photo1.jpg"
    if os.path.exists(path):
        with open(path, "rb") as photo:
            await message.answer_photo(
                photo=photo,
                caption=f"<b>Привет!</b>\n\nЯ — SmartCloserBot, умный Telegram-ассистент, который покажет, как бот может продавать услуги 24/7. Выбери, что интересно👇",
                reply_markup=main_keyboard
            )
    else:
        await message.answer("Привет! (фото не найдено)", reply_markup=main_keyboard)

# Обработка кнопок
@dp.message(F.text.in_(["📦 Услуги и цены", "📍 Где применяется"]))
async def static_answers(message: types.Message):
    if message.text == "📦 Услуги и цены":
        await message.answer("💼 У нас есть:\n– Telegram-боты от 5 до 150 тыс ₽\n– AI-ассистенты\n– Чат-боты с CRM\n\nПиши, расскажу подробнее!")
    elif message.text == "📍 Где применяется":
        await message.answer("📍 Telegram-боты полезны для:\n– Продаж\n– Консультаций\n– Поддержки клиентов\n– Автоответов\n– Презентаций бизнеса")

# Обработка свободных сообщений
@dp.message()
async def handle_message(message: types.Message):
    user_id = message.from_user.id
    text = message.text.strip()

    if await is_message_suspicious_ai(text):
        await message.answer("⚠️ Похоже, это бессмысленное сообщение. Попробуй иначе.")
        return

    if user_id not in chat_memory:
        chat_memory[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    chat_memory[user_id].append({"role": "user", "content": text})

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=chat_memory[user_id][-10:],
            temperature=0.7,
            max_tokens=300
        )
        reply = response.choices[0].message.content.strip()
        chat_memory[user_id].append({"role": "assistant", "content": reply})
        await message.answer(reply)
    except Exception as e:
        print("OpenAI error:", e)
        await message.answer("Произошла ошибка. Попробуйте позже.")

# Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
