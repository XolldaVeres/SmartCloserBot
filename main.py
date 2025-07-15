import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import asyncio
import openai

# Для Railway: dotenv только локально
if os.getenv("RAILWAY_ENVIRONMENT") is None:
    from dotenv import load_dotenv
    load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))

openai.api_key = OPENAI_API_KEY

dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
router = dp

# Умная генерация и фильтрация заявки
async def process_text_with_openai(text: str) -> str:
    prompt = f"""
Ты — Telegram-ассистент-продажник. Пользователь прислал следующее сообщение:

"{text}"

Если это спам, мусор или случайный набор букв — напиши "❌ Неразборчивое сообщение".  
Если это адекватный запрос — перепиши его красиво, грамотно, убедительно, как заявка для Telegram-бота, добавь преимущества, эмоции, расширь короткий текст.
"""
    try:
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.8,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка при обработке текста."

@router.message()
async def handle_message(message: Message):
    answer = await process_text_with_openai(message.text)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🤖 Заказать бота", url="https://t.me/your_bot_username")],
            [InlineKeyboardButton(text="💬 Связаться", url="https://t.me/your_manager_username")],
        ]
    )
    await message.answer(answer, reply_markup=kb)

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
