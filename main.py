import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
import openai

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

user_data = {}

# КНОПКИ
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔍 Что умеет бот?", callback_data="about")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="apply")]
])

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=photo,
            caption=(
                f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
                f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
                f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
                f"Если не знаешь, что писать — я подскажу 🧠"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer(
            f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
            f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
            f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
            f"Если не знаешь, что писать — я подскажу 🧠",
            reply_markup=keyboard
        )

@dp.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    await callback.message.answer(
        "📌 Этот бот собирает информацию от клиента:\n"
        "• Чем занимается\n"
        "• Что нужно от бота\n"
        "• Цель, стиль, бюджет\n"
        "• Есть ли материалы (фото, видео, текст)\n\n"
        "И передаёт тебе готовую анкету 💼"
    )

@dp.callback_query(F.data == "apply")
async def start_form(callback: CallbackQuery):
    user_data[callback.from_user.id] = {}
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Франшиза детского сада», «Приёмка квартир» и т.д.)")

@dp.message(F.text)
async def collect_info(message: Message):
    uid = message.from_user.id
    if uid not in user_data:
        return

    data = user_data[uid]

    steps = [
        "activity",
        "goal",
        "important",
        "materials",
        "ai_help",
        "budget"
    ]

    prompts = {
        "activity": "2️⃣ Что ты хочешь от бота? (Например: «Собирать заявки», «Продавать услуги», «Показывать примеры»)",
        "goal": "3️⃣ Что для тебя главное? (Доверие, простота, скорость и т.д.)",
        "important": "4️⃣ Есть ли у тебя фото, видео или текст? Напиши — «да» или «нет»",
        "materials": "5️⃣ Хочешь, чтобы бот с ИИ помогал отвечать? Напиши — «да» или «нет»",
        "ai_help": "6️⃣ Бюджет? Или сколько ты готов потратить?",
        "budget": None
    }

    for step in steps:
        if step not in data:
            data[step] = message.text
            next_step = prompts[step]
            if next_step:
                await message.answer(next_step)
            else:
                info = user_data.pop(uid)
                summary = (
                    f"📩 <b>Новая заявка от @{message.from_user.username}:</b>\n"
                    f"1. {info['activity']}\n"
                    f"2. {info['goal']}\n"
                    f"3. {info['important']}\n"
                    f"4. {info['materials']}\n"
                    f"5. {info['ai_help']}\n"
                    f"6. {info['budget']}"
                )
                await message.answer("Спасибо! Я передал заявку. Мы свяжемся с тобой 📬")
                await bot.send_message(chat_id=OWNER_ID, text=summary)
            break
    else:
        # Включаем умный ответ OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты умный ассистент, который помогает предпринимателям с ботами и заявками."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = response.choices[0].message.content
        await message.answer(reply)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
