import os
import json
import logging
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, CallbackQuery, InputMediaPhoto,
    InputMediaVideo, InputMediaDocument, InlineKeyboardButton,
    InlineKeyboardMarkup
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
    "1": "Что ты умеешь как Telegram-бот?",
    "2": "Как ты собираешь заявки от клиентов?",
    "3": "Как Telegram-бот помогает бизнесу?",
    "4": "Чем ты полезнее обычного сайта?",
    "5": "Сколько стоит бот и от чего зависит цена?",
    "6": "Можно ли продать такого бота дороже?",
    "7": "Как выделиться с помощью Telegram-бота?",
    "8": "Есть примеры готовых решений?"
}

start_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку", callback_data="form")],
    [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="🗨 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="📞 Связаться", callback_data="contacts")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    name = memory.get(user_id, {}).get("name")
    photo = FSInputFile("images/photo3.jpg")
    greeting = f"С возвращением, {name}! 😊" if name else "Добро пожаловать, босс 😎"
    caption = (
        f"{greeting}\n\n"
        "Я Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать\n\n"
        "Я умею:\n"
        "— вести диалог с интересом и уважением 🧠\n"
        "— отвечать на любые вопросы клиента 💬\n"
        "— собирать заявку по шаблону 📋\n"
        "— работать без выходных и пауз ⏰\n"
        "— выглядеть как элитный продукт 🧬\n"
        "— усиливать доверие к вам и вашим услугам 🌟\n"
        "— и просто приятно удивлять 😌\n\n"
        "Я уже помогала создать таких ботов, как:\n@DetailingShowroomBot\n@santafe2025_bot\n\n"
        "Чтобы начать — нажмите кнопку ниже. Я вас жду 🌷"
    )
    await message.answer_photo(photo, caption=caption, reply_markup=start_keyboard)

@dp.callback_query(F.data == "contacts")
async def contacts_handler(callback: CallbackQuery):
    await callback.message.answer("📞 Контакты:\n@CVmorion\n89990804597")

@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    text = "Часто задаваемые вопросы:\n\n"
    for key, question in faq_data.items():
        text += f"{key}. {question}\n"
    text += "\nНапишите цифру или сам вопрос — я с радостью отвечу 💕"
    await callback.message.answer(text)

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)]
    media = [InputMediaPhoto(media=photo) for photo in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer("💼 Услуги и цены:\n\n— Telegram-бот ассистент: от 10 000 ₽\n— Индивидуальные функции: от 3 000 ₽\n— Под ключ: от 50 000 ₽ в зависимости от задач\n— Поддержка: от 2 000 ₽ в месяц")

@dp.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer("📍 Где применяется:\n— Продажи\n— Консультации\n— Запись на услуги\n— Презентация бизнеса\n— Автоматизация заявок")

@dp.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "name", "attachments": []}
    save_memory(memory)
    await callback.message.answer("📝 Представьтесь, пожалуйста. Как вас зовут или как можно обращаться?")

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "chat"}
    save_memory(memory)
    await callback.message.answer("Я рядом, можем просто пообщаться. Спросите что угодно 🌸")

@dp.message()
async def ai_handler(message: Message):
    user_id = str(message.from_user.id)
    memory = load_memory()
    session = memory.get(user_id, {})
    text = message.text.strip() if message.text else ""
    name = session.get("name")
    stage = session.get("stage")

    if stage == "media" and (message.photo or message.document or message.video):
        file_id = (
            message.photo[-1].file_id if message.photo else
            message.document.file_id if message.document else message.video.file_id
        )
        session.setdefault("attachments", []).append(file_id)
        memory[user_id] = session
        save_memory(memory)
        await message.answer("Файл принят! Можете прислать ещё, или просто напишите описание проекта 📝")
        return

    if not text and stage not in ("chat", "name", "goal", "price", "media"):
        await message.answer("Хм... Похоже, это не совсем текст 😅 Попробуйте ещё раз?")
        return
    if len(text) < 2 and stage not in ("chat", "name", "goal", "price", "media"):
        await message.answer("Фраза получилась слишком короткой 🤔 Напишите чуть подробнее, я постараюсь понять!")
        return

    for key, question in faq_data.items():
        if text == key or text.lower() in question.lower():
            response = await openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "Ты Telegram-ассистентка по имени Элиан. Отвечай на FAQ понятно, с теплотой и ссылкой на заявку."},
                    {"role": "user", "content": question}
                ],
                temperature=0.6
            )
            await message.answer(response.choices[0].message.content + "\n\nЕсли хотите — можем сразу оформить заявку 📋")
            return

    if stage == "name":
        session["name"] = text
        session["stage"] = "goal"
        await message.answer("✨ Что вы хотите реализовать? Например: Telegram-бот для салона красоты")
    elif stage == "goal":
        session["goal"] = text
        session["stage"] = "price"
        await message.answer("💸 Примерный бюджет? Например: до 30 000 ₽")
    elif stage == "price":
        session["price"] = text
        session["stage"] = "media"
        await message.answer("📎 У вас есть материалы или примеры? Пришлите фото, файл, ссылку или просто опишите проект ✍️")
    elif stage == "media":
        session["media"] = text
        session["stage"] = "done"
        username = message.from_user.username or "—"
        tg_link = f"@{username}" if username else "—"
        attachments = session.get("attachments", [])
        text_out = (
            f"<b>Новая заявка от {session['name']}</b>\n\n"
            f"<b>Цель:</b> {session['goal']}\n"
            f"<b>Бюджет:</b> {session['price']}\n"
            f"<b>Материалы:</b> {session['media']}\n"
            f"{'📎 Файлы: есть' if attachments else ''}\n"
            f"<b>Telegram:</b> {tg_link}\n"
            f"<b>ID:</b> {user_id}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text_out)
        for file_id in attachments:
            await bot.send_document(chat_id=OWNER_ID, document=file_id)
        await message.answer("Спасибо большое, ваша заявка отправлена 🌹 Если будет что-то ещё — пишите в любое время!")
    else:
        system_prompt = (
            "Ты — Telegram-ассистентка по имени Элиан. "
            "Ты общаешься тепло, живо, с лёгким юмором. "
            "Если спрашивают про цены — говори: от 10 000 ₽, кастомизация от 3 000 ₽, под ключ от 50 000 ₽. "
            "Контакты — @CVmorion и 89990804597. "
            "Не уводи к другим ботам. Отвечай по делу, но не сухо. "
            "Можешь пошутить, поддержать, помочь с выбором услуги, пригласить оставить заявку."
        )
        if name:
            text = f"{name}, {text}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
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
