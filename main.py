import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
from openai import AsyncOpenAI
import asyncio

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

user_data = {}

# КНОПКИ
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔍 Что умеет бот?", callback_data="about")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="apply")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")]
])

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
        "Помогаю собирать заявки, оформлять их красиво и отвечать на вопросы.\n"
        "Нажми на кнопку ниже или просто напиши 🧠"
    )
    if os.path.exists(photo_path):
        await bot.send_photo(chat_id=message.chat.id, photo=FSInputFile(photo_path), caption=caption, reply_markup=keyboard)
    else:
        await message.answer(caption, reply_markup=keyboard)

@dp.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    await callback.message.answer(
        "📌 Бот помогает собрать информацию от клиента:\n"
        "• Чем вы занимаетесь\n"
        "• Цель и задачи\n"
        "• Есть ли материалы (фото, видео, текст)\n"
        "• Хотите ли ИИ-помощь\n\n"
        "Я всё передам красиво оформленным сообщением 💼"
    )

@dp.callback_query(F.data == "chat")
async def just_chat(callback: CallbackQuery):
    await callback.message.answer("✉️ Просто напиши свой вопрос, и я постараюсь помочь!")

@dp.callback_query(F.data == "apply")
async def start_form(callback: CallbackQuery):
    user_data[callback.from_user.id] = {}
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Приёмка квартир», «Маркетинг», «Продажа авто»)")

@dp.message(F.text)
async def collect_info(message: Message):
    uid = message.from_user.id
    if uid not in user_data:
        await handle_chat(message)
        return

    data = user_data[uid]

    steps = ["activity", "goal", "important", "materials", "ai_help", "budget"]
    prompts = {
        "activity": "2️⃣ Что вы хотите от бота? (Например: «Собирать заявки», «Продавать», «Показывать услуги»)",
        "goal": "3️⃣ Что для вас главное? (Доверие, простота, скорость и т.д.)",
        "important": "4️⃣ Есть ли у вас фото, видео или текст? Напишите — «да» или «нет»",
        "materials": "5️⃣ Хотите, чтобы бот с ИИ помогал отвечать? Напишите — «да» или «нет»",
        "ai_help": "6️⃣ Укажите примерный бюджет или ожидания по затратам",
        "budget": None
    }

    for step in steps:
        if step not in data:
            if message.text.lower() in ["привет", "хз", "че", "ок", "понятно"]:
                await message.answer("🙂 Расскажите немного подробнее, чтобы я понял вас лучше!")
                return

            data[step] = message.text.strip()
            next_prompt = prompts[step]
            if next_prompt:
                await message.answer(next_prompt)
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
                await message.answer("Спасибо! Я передал заявку. Мы свяжемся с вами 📬")
                await bot.send_message(chat_id=OWNER_ID, text=summary)
            return

    await handle_chat(message)

async def handle_chat(message: Message):
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты тёплый и умный ассистент, который помогает людям с ботами и заявками. Отвечай кратко и по-доброму."},
                {"role": "user", "content": message.text}
            ]
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception as e:
        await message.answer("⚠️ Произошла ошибка при ответе ИИ. Попробуйте ещё раз позже.")
        logging.error(f"OpenAI error: {e}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
