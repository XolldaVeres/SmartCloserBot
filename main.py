import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, CallbackQuery, InputMediaPhoto,
    InlineKeyboardButton, InlineKeyboardMarkup
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

if not os.path.exists("memory.json"):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    with open("memory.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

faq_questions = [
    "1. Что ты умеешь?",
    "2. Как собрать заявку?",
    "3. Зачем Telegram-бот в бизнесе?",
    "4. Почему ты лучше сайта?",
    "5. Сколько стоит?",
    "6. Могу ли я продать бота дороже?",
    "7. Как отличаться от конкурентов?",
    "8. Какие есть примеры?"
]

faq_prompt = "Ты — Telegram-ассистентка по имени Элиан. Отвечай кратко, тепло и профессионально. Это вопрос из блока FAQ:"

start_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку", callback_data="form")],
    [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="🗨 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    await message.answer_photo(photo, caption=(
        "Добро пожаловать, босс 😎\n\n"
        "Я Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать\n\n"
        "Я умею:\n"
        "— вести диалог с интересом и уважением 🧠\n"
        "— отвечать на любые вопросы клиента 💬\n"
        "— собирать заявку по шаблону 📋\n"
        "— работать без выходных и пауз ⏰\n"
        "— выглядеть как элитный продукт 🧬\n"
        "— усиливать доверие к вам и вашим услугам 🌟\n"
        "— и просто приятно удивлять 😌\n\n"
        "Чтобы начать — нажмите кнопку ниже. Я вас жду 🌷"
    ), reply_markup=start_keyboard)

@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    await callback.message.answer("Часто задаваемые вопросы:\n\n" + "\n".join(faq_questions) + "\n\nНапишите цифру вопроса, например <b>3</b>.")

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)]
    media = [InputMediaPhoto(media=photo) for photo in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer("💼 Услуги и цены:\n\n– Telegram-бот ассистент: от 10 000 ₽\n– Индивидуальные функции: от 3 000 ₽\n– Поддержка: от 2 000 ₽ в месяц")

@dp.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer("📍 Где применяется:\n– Продажи\n– Консультации\n– Запись на услуги\n– Презентация бизнеса\n– Автоматизация заявок")

@dp.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "name"}
    save_memory(memory)
    await callback.message.answer("Как к вам обращаться? (Например: Алексей)")

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "chat"}
    save_memory(memory)
    await callback.message.answer("Можем просто пообщаться. Спрашивайте что угодно 😊")

@dp.message()
async def ai_handler(message: Message):
    user_id = str(message.from_user.id)
    memory = load_memory()
    session = memory.get(user_id, {})
    text = message.text.strip()

    if not text or set(text.lower()) <= set("йцукенгшщзхфывапролдячсмитьбю "):
        await message.answer("Что-то неразборчиво, босс. Попробуйте ещё раз 🙈")
        return

    if text.isdigit() and text in map(str, range(1, 9)):
        idx = int(text) - 1
        question = faq_questions[idx][3:]
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": faq_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.6
        )
        await message.answer(response.choices[0].message.content)
        return

    if session.get("stage") == "chat":
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": "Ты Telegram-ассистентка Элиан. Отвечай умно, живо, тепло. Добавляй лёгкие фразы и юмор, если уместно. Обращайся с уважением, называй 'босс'."},
            {"role": "user", "content": message.text}
        ]
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            temperature=0.7
        )
        await message.answer(response.choices[0].message.content)
        return

    if session.get("stage") == "name":
        session["name"] = message.text
        session["stage"] = "goal"
        await message.answer("Что вы хотите создать? (например: Telegram-бот для записи в салон)")
    elif session.get("stage") == "goal":
        session["goal"] = message.text
        session["stage"] = "price"
        await message.answer("Есть бюджет или ориентир? (Например: до 30 000 ₽)")
    elif session.get("stage") == "price":
        session["price"] = message.text
        session["stage"] = "media"
        await message.answer("Есть фото/видео/ссылка на ваш проект? (Можно прислать ссылку или описание)")
    elif session.get("stage") == "media":
        session["media"] = message.text
        session["stage"] = "done"
        memory[user_id] = session
        save_memory(memory)
        text = (
            f"<b>Новая заявка от {session.get('name')}</b>\n\n"
            f"<b>Цель:</b> {session.get('goal')}\n"
            f"<b>Бюджет:</b> {session.get('price')}\n"
            f"<b>Материалы:</b> {session.get('media')}\n"
            f"<b>Telegram:</b> @{message.from_user.username or '—'}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text)
        await message.answer("Спасибо, босс! Ваша заявка отправлена, скоро свяжемся 👑")
    else:
        await message.answer("Напишите /start или нажмите кнопку, чтобы начать 👋")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
