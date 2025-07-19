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

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer_photo(
        photo=FSInputFile("images/photo2.jpg"),
        caption="Добро пожаловать, босс 😎\n\nЯ Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать 💬",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="form")],
            [InlineKeyboardButton(text="💬 Частые вопросы", callback_data="faq")],
            [InlineKeyboardButton(text="📸 Отзывы", callback_data="feedback")]
        ])
    )

@dp.callback_query(F.data == "feedback")
async def send_reviews(callback: CallbackQuery):
    images = [
        FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)
    ]
    media_group = [InputMediaPhoto(media=img) for img in images]
    await bot.send_media_group(callback.message.chat.id, media_group)

@dp.callback_query(F.data == "faq")
async def send_faq(callback: CallbackQuery):
    await callback.message.answer(
        "❓ Частые вопросы:\n\n"
        "— <b>Что ты умеешь?</b>\n"
        "Я умею представлять твой бизнес, отвечать на вопросы, собирать заявки, запоминать предпочтения клиентов и многое другое!\n\n"
        "— <b>Сколько стоит такой бот?</b>\n"
        "Базовая версия — от 10 000 ₽. Индивидуальные улучшения обсуждаются.\n\n"
        "— <b>Можно пример?</b>\n"
        "Прямо сейчас ты общаешься с таким примером 😊"
    )

@dp.callback_query(F.data == "form")
async def start_form(callback: CallbackQuery):
    await callback.message.answer("📝 Давайте заполним заявку.\n\nКак вас зовут?")
    dp.workflow_data[callback.from_user.id] = {"step": "name"}

@dp.message()
async def handle_message(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)

    if user_id not in dp.workflow_data:
        dp.workflow_data[user_id] = {"step": None}

    step = dp.workflow_data[user_id]["step"]

    if step == "name":
        dp.workflow_data[user_id]["name"] = message.text
        dp.workflow_data[user_id]["step"] = "goal"
        await message.answer("💡 Что вы хотите? (бот, сайт, презентация...)")
    elif step == "goal":
        dp.workflow_data[user_id]["goal"] = message.text
        dp.workflow_data[user_id]["step"] = "budget"
        await message.answer("💰 Примерный бюджет?")
    elif step == "budget":
        dp.workflow_data[user_id]["budget"] = message.text
        dp.workflow_data[user_id]["step"] = "contacts"
        await message.answer("📞 Как с вами связаться? (телефон, Telegram и т.д.)")
    elif step == "contacts":
        dp.workflow_data[user_id]["contacts"] = message.text
        data = dp.workflow_data[user_id]
        del data["step"]

        text = (
            "<b>🆕 Новая заявка:</b>\n\n"
            f"<b>Имя:</b> {data['name']}\n"
            f"<b>Цель:</b> {data['goal']}\n"
            f"<b>Бюджет:</b> {data['budget']}\n"
            f"<b>Контакты:</b> {data['contacts']}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text)
        await message.answer("🎉 Спасибо, заявка отправлена! Я свяжусь с вами в ближайшее время.")
        dp.workflow_data[user_id] = {"step": None}
    else:
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": "Ты умный Telegram-бот для бизнеса. Отвечай тепло, с заботой, уважительно. Обращайся к клиенту как к 'боссу'."},
            {"role": "user", "content": message.text}
        ]
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=messages
        )
        await message.answer(response.choices[0].message.content)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
