import logging
import os
import asyncio
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
import openai

# Переменные окружения
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# OpenAI и Telegram
openai.api_key = OPENAI_API_KEY
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

# Кнопки
keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="💬 Задать вопрос", callback_data="ask_question")],
    ]
)

# Стартовое сообщение
@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo1.jpg")  # Можно заменить на photo2.jpg
    caption = (
        "👋 <b>Добро пожаловать, сэр!</b>\n\n"
        "Я — <b>Элиан</b>, ваш интеллектуальный Telegram-ассистент 🤖\n\n"
        "🌟 Я умею:\n"
        "• собирать заявки по шаблону\n"
        "• отвечать на любые вопросы\n"
        "• презентовать ваши услуги\n"
        "• запоминать клиентов и вести диалоги 🧠\n"
        "• работать без перерывов 24/7\n\n"
        "📌 Нажмите кнопку ниже — и я всё сделаю красиво и по делу.\n"
        "Я всегда рядом, сэр. 💼✨"
    )
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

# Кнопка «Оставить заявку»
@router.callback_query(F.data == "leave_request")
async def handle_request(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📨 Напишите, какую услугу хотите предложить или оставить заявку. Я всё запишу.")

# Кнопка «Задать вопрос»
@router.callback_query(F.data == "ask_question")
async def handle_question(callback_query: types.CallbackQuery):
    await callback_query.message.answer("💬 Сэр, задайте вопрос — я отвечу лично.")

# ИИ-ответ по тексту
@router.message(F.text)
async def handle_text(message: Message):
    user_input = message.text
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Ты умный Telegram-ассистент по имени Элиан. Обращайся к собеседнику как 'сэр', отвечай уверенно, полезно, но с уважением и теплотой."},
                {"role": "user", "content": user_input}
            ]
        )
        answer = response.choices[0].message.content
        await message.answer(answer)
    except Exception as e:
        await message.answer("⚠️ Временная ошибка при подключении к ИИ. Попробуйте ещё раз чуть позже.")

# Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
