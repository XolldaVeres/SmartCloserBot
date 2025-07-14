import os
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
import openai

# Получаем токены из переменных окружения
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Настройка бота
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai.api_key = OPENAI_API_KEY

# ИИ-ответ через OpenAI
async def ask_openai(prompt: str) -> str:
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты — Telegram-бот-презентация. Отвечаешь кратко, красиво, с примерами. "
                        "Говоришь с доверием, интересом и мягко подталкиваешь к заказу. "
                        "Рассказываешь о Telegram-ботах, их плюсах, применении, стоимости и вариантах."
                    )
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return "⚠️ Ошибка при обращении к ИИ. Попробуйте позже."

# Команда /start
@dp.message(F.text == "/start")
async def cmd_start(message: types.Message):
    photo = FSInputFile("images/presentation.jpg")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Что умеет бот", callback_data="features")],
        [InlineKeyboardButton(text="❓ Есть вопрос — задай", callback_data="ask")],
        [InlineKeyboardButton(text="📦 Услуги и цены", callback_data="services")],
        [InlineKeyboardButton(text="✉️ Хочу такого же", url="https://t.me/your_username")]  # ← замени username на свой
    ])
    await message.answer_photo(photo, caption=(
        "🤖 <b>SmartCloserBot</b> — умный Telegram-бот, который сам продаёт, объясняет и ведёт клиента.\n\n"
        "📍 Я покажу:\n"
        "• как работает бот\n"
        "• зачем он бизнесу\n"
        "• и почему такой бот нужен именно тебе\n\n"
        "👇 Жми кнопку и начнём!"
    ), reply_markup=kb)

# Блок: Что умеет бот
@dp.callback_query(F.data == "features")
async def features(callback: types.CallbackQuery):
    await callback.message.answer(
        "🚀 <b>Что умеет бот:</b>\n"
        "— Отвечает клиентам 24/7 🤖\n"
        "— Делает презентации и рассылки 💬\n"
        "— Закрывает на покупку без давления 💡\n"
        "— Принимает заявки 📝\n"
        "— Работает с ИИ — без шаблонов 🧠\n"
        "— Не требует вмешательства: всё под ключ 🛠️"
    )

# Блок: Услуги и цены
@dp.callback_query(F.data == "services")
async def services(callback: types.CallbackQuery):
    await callback.message.answer(
        "💼 <b>Услуги, которые ты можешь заказать:</b>\n\n"
        "🔹 Бот-презентация — от 5 000 ₽\n"
        "🔹 Бот-ассистент с ИИ — от 10 000 ₽\n"
        "🔹 Бот-продажник / автоворонка — от 10 000 ₽\n"
        "🔹 Бот-рассылка + воронка — от 15 000 ₽\n\n"
        "✨ Всё настраиваю сам — без забот. Ты просто получаешь готовый инструмент, который работает.\n\n"
        "✉️ Хочешь такой — жми «Хочу такого же» ⬆️"
    )

# Блок: Задать вопрос — активирует ИИ
@dp.callback_query(F.data == "ask")
async def ask_ai(callback: types.CallbackQuery):
    await callback.message.answer("🧠 Напиши свой вопрос — я, как ИИ, с радостью помогу и всё объясню!")

# Ответ на любое сообщение — через GPT
@dp.message()
async def ai_answer(message: types.Message):
    reply = await ask_openai(message.text)
    await message.answer(reply)

# Запуск polling
async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
