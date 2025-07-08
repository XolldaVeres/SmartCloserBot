import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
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

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/presentation.jpg")
    caption = (
        "<b>✅ Бот запущен! Всё работает. 🚀</b>\n\n"
        "Продающий Telegram-бот для товара или услуги:\n"
        "— Показывает клиенту фото\n"
        "— Пишет текст\n"
        "— Собирает заявки"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Показать демо 🚀", callback_data="demo")]
    ])
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

@router.callback_query(F.data == "demo")
async def demo_handler(callback: CallbackQuery):
    await callback.answer("Скоро будет демо", show_alert=True)

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    dp.include_router(router)
    dp.startup.regist
