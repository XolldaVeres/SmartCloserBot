import logging
import openai
import os
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, FSInputFile, InputMediaPhoto, CallbackQuery
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.media_group import MediaGroupBuilder
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY

keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🧠 Что умеет бот", callback_data="features")],
    [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="❓ Есть вопрос — задай", callback_data="ask")],
    [InlineKeyboardButton(text="📸 Примеры фото", callback_data="photos")],
    [InlineKeyboardButton(text="✉️ Хочу такого же", url="https://t.me/your_username")]  # замени на свой Telegram
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    await message.answer_photo(
        photo=FSInputFile("images/photo1.jpg"),
        caption=(
            "🤖 <b>Привет! Я — SmartCloserBot</b>\n\n"
            "Я не просто бот. Я — твой помощник, продавец, ассистент и презентация в одном.\n"
            "Готов показать, как Telegram-бот может работать за тебя:\n\n"
            "• Отвечать клиентам 24/7\n"
            "• Продавать без усилий\n"
            "• Делать рассылки, презентации, принимать заявки\n\n"
            "📍 Жми на кнопки и посмотри сам 👇"
        ),
        reply_markup=keyboard
    )

@router.callback_query(F.data == "features")
async def features(callback: CallbackQuery):
    await callback.message.answer(
        "⚙️ <b>Что умеет такой бот:</b>\n"
        "• 💬 Автоответы на вопросы\n"
        "• 🧠 ИИ-ассистент 24/7\n"
        "• 🔥 Продаёт без продавца\n"
        "• 📸 Показывает фото/товар\n"
        "• 📦 Принимает заявки\n"
        "• 📣 Делает рассылки\n"
        "• 🎯 Всё настраивается под бизнес"
    )

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💼 <b>Мои услуги:</b>\n\n"
        "🔹 Бот-презентация — от 5 000 ₽\n"
        "🔹 Бот-ассистент с ИИ — от 10 000 ₽\n"
        "🔹 Бот-продажник / автоворонка — от 10 000 ₽\n"
        "🔹 Бот-рассылка + автоворонка — от 15 000 ₽\n\n"
        "Все боты работают 24/7, не требуют от тебя знаний или настройки. Всё сделаю под ключ 🛠️"
    )

@router.callback_query(F.data == "photos")
async def photos(callback_query: CallbackQuery):
    media_group = MediaGroupBuilder(caption="📸 Примеры фото в Telegram-боте")
    for i in range(1, 10):
        file = FSInputFile(f"images/photo{i}.jpg")
        media_group.add(type="photo", media=file)
    await callback_query.message.answer_media_group(media_group.build())

@router.callback_query(F.data == "ask")
async def ask_ai(callback: CallbackQuery):
    await callback.message.answer("🧠 Напиши свой вопрос — я (ИИ) отвечу и помогу!")

@router.message()
async def gpt_answer(message: Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": (
                    "Ты — профессиональный Telegram-бот-презентация. "
                    "Отвечай понятно, красиво и помогай клиенту понять, зачем ему бот. "
                    "Подводи к покупке легко, как друг. Используй смайлики, объясняй с примерами."
                )},
                {"role": "user", "content": message.text}
            ],
            temperature=0.7,
            max_tokens=500
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception:
        await message.answer("⚠️ Ошибка при обращении к ИИ. Попробуй позже.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
