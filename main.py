import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import InputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.dispatcher.webhook import SendMessage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from fastapi import FastAPI
import uvicorn

TOKEN = os.getenv("TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# --- Стартовое сообщение с изображением и кнопками ---
@dp.message(commands=["start"])
async def cmd_start(message: types.Message):
    photo = InputFile("images/Profile.jpg")  # путь к вашей картинке
    caption = (
        "👋 Привет! Я — твой новый презентационный помощник.\n\n"
        "✨ Я показываю, как ИИ может продавать, вовлекать и очаровывать.\n"
        "🎯 Провожу клиента к цели без лишних слов и усилий.\n"
        "🎁 Умею говорить голосом, работать 24/7, отвечать на вопросы,\n"
        "и главное — превращаю интерес в покупку.\n\n"
        "📌 Нажми кнопку и посмотри, как это работает.\n(А если захочешь себе такого — тоже подскажу 😏)"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Попробовать ➤", callback_data="try_bot")],
        [InlineKeyboardButton(text="Заказать такого же 💼", callback_data="order_bot")],
        [InlineKeyboardButton(text="Оставить заявку 📝", callback_data="leave_request")]
    ])
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    if call.data == "try_bot":
        await call.message.answer("🔍 Демонстрация началась! Задай мне вопрос ✨")
    elif call.data == "order_bot":
        await call.message.answer("💬 Напиши, и мы обсудим твоего будущего ИИ-помощника!")
    elif call.data == "leave_request":
        await call.message.answer("📨 Напиши контакт или вопрос — мы скоро свяжемся.")
    await call.answer()

# --- Запуск сервера ---
app = FastAPI()
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

@app.on_event("startup")
async def on_startup():
    await bot.set_webhook(WEBHOOK_URL)

SimpleRequestHandler(dispatcher=dp, webhook_path="/webhook").register(app, bot)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080)
