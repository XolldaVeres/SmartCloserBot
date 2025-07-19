import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, CallbackQuery, InputMediaPhoto,
    InlineKeyboardButton, InlineKeyboardMarkup, PhotoSize
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI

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

faq_data = {
    "1": "Что ты умеешь как Telegram-бот? 🤖",
    "2": "Как ты собираешь заявки от клиентов? 📝",
    "3": "Как Telegram-бот помогает бизнесу? 📈",
    "4": "Чем ты полезнее обычного сайта? 🖥",
    "5": "Сколько стоит бот и от чего зависит цена? 💰",
    "6": "Можно ли продать такого бота дороже? 📊",
    "7": "Как выделиться с помощью Telegram-бота? 🌟",
    "8": "Есть примеры готовых решений? 📌"
}

start_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="form")],
    [InlineKeyboardButton(text="📌 Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    name = memory.get(user_id, {}).get("name")
    greeting = f"С возвращением, {name}! 😊" if name else "Добро пожаловать, босс 😎"
    caption = (
        f"{greeting}\n\n"
        "Я Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать 🥰\n\n"
        "Вот что я умею:\n"
        "• вести диалог с интересом и уважением 🧠\n"
        "• отвечать на вопросы клиента 💬\n"
        "• собирать заявки по шаблону 📋\n"
        "• работать без выходных и пауз ⏰\n"
        "• усиливать доверие к вам и вашим услугам 🌟\n"
        "• и просто приятно удивлять 😌\n\n"
        "Я помогла создать таких ботов:\n@DetailingShowroomBot\n@santafe2025_bot\n\n"
        "Нажмите кнопку ниже, я рядом 💐"
    )
    photo = FSInputFile("images/photo3.jpg")
    await message.answer_photo(photo, caption=caption, reply_markup=start_keyboard)

@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    text = "Часто задаваемые вопросы:\n\n"
    for key, question in faq_data.items():
        text += f"{key}. {question}\n"
    text += "\nНапишите цифру или сам вопрос — я с радостью отвечу 🌷"
    await callback.message.answer(text)

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)]
    media = [InputMediaPhoto(media=photo) for photo in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer(
        "💼 Услуги и цены:\n\n"
        "— Telegram-бот ассистент: от 10 000 ₽\n"
        "— Умные сценарии общения: от 5 000 ₽\n"
        "— Индивидуальные функции: от 3 000 ₽\n"
        "— Полностью под ключ: от 50 000 ₽\n"
        "— Поддержка и обновления: от 2 000 ₽ в месяц\n\n"
        "Связаться: @CVmorion или +7 999 080-45-97 📞"
    )

@dp.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где применяется:\n\n"
        "• Продажи и консультации\n"
        "• Запись на услуги и бронирование\n"
        "• Презентация бизнеса\n"
        "• Автоматизация сбора заявок\n"
        "• Создание доверия и экспертности"
    )

@dp.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "name", "media_files": []}
    save_memory(memory)
    await callback.message.answer("Как мне к вам обращаться, сэр? 😊")

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "chat"}
    save_memory(memory)
    await callback.message.answer("Давайте просто поболтаем ☕ Спрашивайте что угодно!")

@dp.message()
async def ai_handler(message: Message):
    user_id = str(message.from_user.id)
    memory = load_memory()
    session = memory.get(user_id, {})
    text = message.text.strip() if message.text else None
    name = session.get("name")

    if not session:
        session = {"stage": "chat"}
        memory[user_id] = session

    if not text and not message.photo:
        await message.answer("Пока не совсем поняла 🤔 Можете уточнить, пожалуйста?")
        return

    if message.photo and session.get("stage") == "media":
        file_id = message.photo[-1].file_id
        session.setdefault("media_files", []).append(file_id)
        memory[user_id] = session
        save_memory(memory)
        await message.answer("Фото получено! Можете отправить ещё или написать описание ✍️")
        return

    if not text:
        return

    for key, question in faq_data.items():
        if text == key or text.lower() in question.lower():
            response = await openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "Ты Telegram-ассистентка по имени Элиан. Отвечай на FAQ кратко, дружелюбно, с призывом к действию."},
                    {"role": "user", "content": question}
                ],
                temperature=0.6
            )
            await message.answer(response.choices[0].message.content)
            return

    if session.get("stage") == "name":
        session["name"] = text
        session["stage"] = "goal"
        await message.answer("Что вы хотите создать, сэр? Например: Telegram-бот для записи в салон ✨")
    elif session.get("stage") == "goal":
        session["goal"] = text
        session["stage"] = "price"
        await message.answer("Есть ли у вас ориентир по бюджету? Например: до 30 000 ₽ 💸")
    elif session.get("stage") == "price":
        session["price"] = text
        session["stage"] = "media"
        await message.answer("Есть фото, видео или ссылка на ваш проект? Можно просто описание ✍️")
    elif session.get("stage") == "media":
        session["media"] = text
        session["stage"] = "done"
        memory[user_id] = session
        save_memory(memory)
        media_info = "\n".join(session.get("media_files", [])) or "—"
        text = (
            f"<b>Новая заявка от {session.get('name')}</b>\n\n"
            f"<b>Цель:</b> {session.get('goal')}\n"
            f"<b>Бюджет:</b> {session.get('price')}\n"
            f"<b>Материалы:</b> {session.get('media')}\n"
            f"<b>Файлы:</b> {media_info}\n"
            f"<b>Telegram:</b> @{message.from_user.username or '—'}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text)
        await message.answer("Спасибо большое, ваша заявка получена 🌸 Я скоро всё передам моему создателю!")
    else:
        system_prompt = (
            f"Ты Telegram-ассистентка Элиан. Общайся тепло, уверенно, с юмором и пользой.\n"
            f"Ты умеешь рассказывать, чем можешь быть полезна, предлагать оставить заявку или подсказать цену. "
            f"Обращайся по имени, если оно известно. Не будь скучной — ты элитный помощник 😎"
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{name + ', ' if name else ''}{text}"}
        ]
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            temperature=0.75
        )
        await message.answer(response.choices[0].message.content)

    memory[user_id] = session
    save_memory(memory)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
