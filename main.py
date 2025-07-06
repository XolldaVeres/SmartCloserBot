from aiogram import Bot, Dispatcher, F, types
from aiogram.types import InputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.markdown import hbold
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import os

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

@dp.message(F.text == "/start")
async def cmd_start(message: types.Message):
    photo = InputFile("profile.jpg")  # путь к вашей картинке
    caption = (
        "<b>Я — твой презентационный помощник.</b>\n"
        "\n✨ Бот, который может продавать, вовлекать и очаровывать.\n"
        "🪄 Система без лишних слов и усилий.\n"
        "🤖 Готов помочь, работать 24/7, отвечать на вопросы.\n"
        "\nЕсли интерес в покупку или \u2728\n"
        "Посмотри, как это работает! (\u2728 и закажи себе такого — тоже понадобится 😉)"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Попробовать бота ✨", callback_data="try_bot")],
        [InlineKeyboardButton(text="Заказать такого же 🤖", callback_data="order_bot")],
        [InlineKeyboardButton(text="Оставить заявку 📩", callback_data="leave_request")],
    ])
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    if call.data == "try_bot":
        await call.message.answer("✨ Демонстрация началась! Задай мне вопрос ✨")
    elif call.data == "order_bot":
        await call.message.answer("🛠 Напиши, и мы обсудим твоего будущего ИИ-помощника!")
    elif call.data == "leave_request":
        await call.message.answer("📩 Напиши, и я передам заявку! Менеджер свяжется с тобой.")

@dp.message()
async def handle_message(message: types.Message):
    await message.answer("Напиши /start или нажми кнопку для начала ✨")

app = web.Application()
SimpleRequestHandler(dispatcher=dp, webhook_path="/webhook").register(app, path="/")
setup_application(app, dp, bot=bot, webhook_path="/webhook")
