import logging
import os
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.markdown import hbold
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import html
from aiogram.types import Message
from aiogram.fsm.storage.memory import MemoryStorage
from fastapi import FastAPI
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
import uvicorn

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

app = FastAPI()

keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="💬 Задать вопрос", callback_data="ask_question")],
    ]
)

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo_path = "images/photo1.jpg"
    photo = FSInputFile(photo_path)
    caption = (
        "👋 <b>Добро пожаловать, сэр!</b>\n\n"
        "Я — <b>Элиан</b>, ваш интеллектуальный Telegram-ассистент 🤖\n\n"
        "🌟 Помогаю:\n"
        "• собирать заявки\n"
        "• отвечать на вопросы\n"
        "• вести клиентов 24/7\n"
        "• презентовать ваши услуги 🎯\n"
        "• не забываю ничего благодаря встроенной памяти 🧠\n\n"
        "📌 Нажмите на кнопку ниже — и я всё сделаю за вас. Уверенно, деликатно, как профессионал.\n"
        "Я всегда рядом, сэр. 💼✨"
    )

    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

@router.callback_query(F.data == "leave_request")
async def handle_request(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📨 Напишите, какую услугу вы хотите предложить клиенту (или оставить заявку).")

@router.callback_query(F.data == "ask_question")
async def handle_question(callback_query: types.CallbackQuery):
    await callback_query.message.answer("💬 Задайте ваш вопрос — я с радостью отвечу.")

@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)

@app.on_event("shutdown")
async def on_shutdown():
    await bot.delete_webhook()

SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
