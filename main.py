from aiogram import Bot, Dispatcher, F, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils import executor
from dotenv import load_dotenv
import os
import openai
import asyncio

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))

openai.api_key = OPENAI_API_KEY
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Кнопки
main_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
main_keyboard.add(
    KeyboardButton("📦 Услуги и цены"),
    KeyboardButton("📍 Где применяется"),
    KeyboardButton("🗨️ Просто пообщаться")
)

# Системный промт
SYSTEM_PROMPT = "Ты — доброжелательный, умный Telegram-бот–ассистент, который ведёт тёплую, но краткую беседу без воды, помогает клиенту понять, зачем нужен Telegram-бот. Ты рассказываешь, чем можешь быть полезен, не навязываешь, но подталкиваешь к заказу, будто это очевидно. Не говори 'я — бот', просто веди беседу, как ассистент с опытом."

# Память для сообщений (можно заменить на внешнюю БД при масштабировании)
chat_memory = {}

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
        return False  # если ошибка — не блокируем сообщение

@dp.message(commands=["start"])
async def start_handler(message: types.Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        with open(photo_path, "rb") as photo:
            await message.answer_photo(
                photo=photo,
                caption="<b>Привет!</b>\n\nЯ — SmartCloserBot, умный Telegram-ассистент, который покажет, как бот может продавать услуги 24/7. Выбери, что интересно👇",
                reply_markup=main_keyboard,
                parse_mode="HTML"
            )
    else:
        await message.answer("Добро пожаловать! (фото не найдено)", reply_markup=main_keyboard)

@dp.message(F.text.in_(["📦 Услуги и цены", "📍 Где применяется"]))
async def static_answers(message: types.Message):
    if message.text == "📦 Услуги и цены":
        await message.answer("💼 У нас есть:\n– Telegram-боты от 5 до 150 тыс ₽\n– AI-ассистенты\n– Чат-боты с CRM\n\nПиши, расскажу подробнее!")
    elif message.text == "📍 Где применяется":
        await message.answer("📍 Telegram-боты полезны для:\n– Продаж\n– Консультаций\n– Поддержки клиентов\n– Автоответов\n– Презентаций бизнеса")

@dp.message()
async def handle_message(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text.strip()

    if await is_message_suspicious_ai(user_text):
        await message.answer("⚠️ Похоже, вы случайно отправили бессмысленное сообщение. Попробуйте иначе.")
        return

    # Инициализация истории
    if user_id not in chat_memory:
        chat_memory[user_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    chat_memory[user_id].append({"role": "user", "content": user_text})

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=chat_memory[user_id][-10:],  # сохраняем до 10 сообщений
            temperature=0.7,
            max_tokens=300
        )
        reply = response.choices[0].message.content.strip()
        chat_memory[user_id].append({"role": "assistant", "content": reply})
        await message.answer(reply)
    except Exception as e:
        await message.answer("Произошла ошибка. Попробуйте позже.")
        print("OpenAI Error:", e)

# Запуск
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
