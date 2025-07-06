import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import InputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiohttp import web

# Переменные среды
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Инициализация бота и диспетчера
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

# Хендлер старта
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    photo = InputFile("profile.jpg")
    text = (
        "<b>Привет! Я твой презентационный помощник.</b>\n"
        "✨ Я покажу, как ИИ может продавать, вовлекать и очаровывать.\n"
        "🤖 Автоответы без лишних слов и усилий.\n"
        "🧠 Готов общаться с клиентом, работать 24/7, отвечать на вопросы.\n"
        "🚀 Убедись в интересе к покупке.\n"
        "👀 Посмотри, как это работает! (А если захочешь себе такого — тоже подскажу 😉)"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Попробовать бота", callback_data="try_bot")],
            [InlineKeyboardButton(text="Заказать такого же 🤖", callback_data="order_bot")],
            [InlineKeyboardButton(text="Оставить заявку 📩", callback_data="leave_request")],
        ]
    )
    await message.answer_photo(photo=photo, caption=text, reply_markup=keyboard)

# Обработка колбэков
@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    if call.data == "try_bot":
        await call.message.answer("✅ Демонстрация началась! Задай мне вопрос ✨")
    elif call.data == "order_bot":
        await call.message.answer("💡 Напиши, и мы обсудим твоего будущего ИИ-помощника!")
    elif call.data == "leave_request":
        await call.message.answer("📨 Заявка отправлена! Мы скоро свяжемся с тобой.")

# AIOHTTP сервер и вебхук
app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot, webhook_path="/webhook").register(app, path="/")
setup_application(app, dp, bot=bot)

# Запуск
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    web.run_app(app, host="0.0.0.0", port=8080)
