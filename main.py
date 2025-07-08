import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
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
async def demo_handler(callback):
    await callback.answer("Скоро будет демо")

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    setup_application(app, dp, bot=bot)  # <=== без await, исправлено
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")  # <=== вручную обработчик
    return app

if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=8080)
