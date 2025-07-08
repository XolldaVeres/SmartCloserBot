import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto, FSInputFile
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import setup_application
from aiogram.client.default import DefaultBotProperties
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()

# Кнопки
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask")],
    [InlineKeyboardButton(text="📌 Хочу пример", callback_data="example")],
    [InlineKeyboardButton(text="✉️ Оставить заявку", callback_data="request")],
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo_path = "images/promo.jpg"  # Фото в папке images
    photo = FSInputFile(photo_path)
    caption = (
        "<b>🚀 Бот запущен! Всё работает.</b>\n\n"
        "Я — Telegram-бот для продаж.\n"
        "Показываю товар, вовлекаю клиента, собираю заявки.\n\n"
        "<i>Вот как выглядит презентация товара.</i>"
    )
    await message.answer_photo(photo, caption=caption, reply_markup=keyboard)

@router.callback_query(F.data.in_("ask example request"))
async def handle_buttons(callback_query):
    text_map = {
        "ask": "💬 Напиши свой вопрос — я постараюсь ответить!",
        "example": "📍 Пример: Вот как может выглядеть продающее сообщение...",
        "request": "✅ Заявка принята! Мы скоро свяжемся."
    }
    data = callback_query.data
    await callback_query.answer()
    await callback_query.message.answer(text_map[data])

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    await setup_application(app, dp, bot=bot)
    return app

if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=8080)
