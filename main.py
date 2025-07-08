import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.client.default import DefaultBotProperties
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Проверка переменных окружения
if not TOKEN or not WEBHOOK_URL:
    raise RuntimeError("❌ Не установлены переменные TOKEN или WEBHOOK_URL")

# Создаём бота и диспетчер
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()


@router.message(F.text == "/start")
async def start_handler(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📌 Показать демо 🚀")]],
        resize_keyboard=True
    )
    await message.answer(
        "✅ Бот запущен! Всё работает. 🚀\n\n"
        "Я — Telegram-бот для продаж.\n"
        "Показываю товар, вовлекаю клиента, собираю заявки.",
        reply_markup=keyboard
    )


@router.message(F.text == "📌 Показать демо 🚀")
async def demo_handler(message: Message):
    # Путь к изображению
    image_path = os.path.join("images", "presentation.jpg")
    photo = FSInputFile(image_path)
    await message.answer_photo(photo, caption="📦 Вот как выглядит презентация товара.")


async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)
    print("✅ Webhook установлен")


async def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)  # Без await

    return app


if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=8080)
