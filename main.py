import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import asyncio
import openai

# Только локально подключаем dotenv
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

# Обработка текста через OpenAI
async def process_text_with_openai(text: str) -> str:
    prompt = f"""
Ты — Telegram-ассистент-продажник. Пользователь прислал сообщение:

"{text}"

1. Если сообщение — это мусор, случайный набор букв, бессмыслица — верни: "❌ Неразборчивое сообщение".
2. Если сообщение адекватное — перепиши его грамотно, красиво, как заявку на создание Telegram-бота. Добавь:
– преимущества бота,
– эмоциональность,
– расширение короткого текста,
– выгоды и цену: "Боты от 5 000 до 10 000₽ под ключ".
"""
    try:
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.9,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка при обработке текста."

@router.message()
async def handle_message(message: Message):
    gpt_text = await process_text_with_openai(message.text)

    # Картинка + описание
    photo_url = "https://telegra.ph/file/31c644d9f2f15c389a9d3.jpg"  # сюда можно свою
    caption = (
        f"<b>🔥 Telegram-боты под ключ</b>\n\n"
        f"{gpt_text}\n\n"
        f"✅ Автоматизация заявок\n"
        f"✅ Умный ИИ-ответчик\n"
        f"✅ Готовность за 1-3 дня\n"
        f"💰 Стоимость от 5 000₽ до 10 000₽"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Связаться", url="https://t.me/your_manager_username")],
        [InlineKeyboardButton(text="📦 Примеры работ", url="https://t.me/your_portfolio_channel")],
        [InlineKeyboardButton(text="🤖 Заказать бота", url="https://t.me/your_bot_username")],
    ])

    try:
        await message.answer_photo(photo=photo_url, caption=caption, reply_markup=keyboard)
    except Exception:
        await message.answer(text=gpt_text, reply_markup=keyboard)

async def main():
    logging.basicConfig(level=logging.INFO)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
