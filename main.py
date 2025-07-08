import os
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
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

# Стартовое сообщение
@router.message(F.text == "/start")
async def start_handler(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📌 Показать демо 🚀")]],
        resize_keyboard=True
    )
    await message.answer(
        "✅ Бот запущен. Всё работает! 🚀\n\n"
        "🤖 Я презентационный Telegram-бот.\n"
        "✨ Показываю товар, веду к покупке и сохраняю заявки 💬",
        reply_markup=keyboard
    )

# Демо
@router.message(F.text == "📌 Показать демо 🚀")
async def demo_handler(message: Message):
    await message.answer(
        "📷 <b>Вот как может выглядеть демонстрация товара</b>:\n"
        "• Фото, видео, кнопки, отзывы\n"
        "• Быстрые ответы, оформление\n"
        "• Убедительное вовлечение и контакт 📞"
    )

# Запуск webhook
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
