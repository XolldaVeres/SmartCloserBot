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
        keyboard=[
            [KeyboardButton(text="📌 Показать демо")],
            [KeyboardButton(text="❓ Почему у нас покупают быстрее?")],
            [KeyboardButton(text="💬 Отзывы"), KeyboardButton(text="🧠 Чат с ботом")]
        ],
        resize_keyboard=True
    )
    await message.answer(
        "✅ Бот запущен. Всё работает! 🚀\n\n"
        "🤖 Я презентационный Telegram-бот.\n"
        "✨ Показываю товар, вовлекаю и сохраняю заявки 💬",
        reply_markup=keyboard
    )

# Демо
@router.message(F.text == "📌 Показать демо")
async def demo_handler(message: Message):
    await message.answer(
        "<b>📍 Демонстрация:</b>\n"
        "• Убедительный текст 💡\n"
        "• Кнопки, ответы, диалог 🔁\n"
        "• Заявка в 1 клик 📲"
    )

# Почему у нас покупают
@router.message(F.text == "❓ Почему у нас покупают быстрее?")
async def comparison_handler(message: Message):
    await message.answer(
        "💰 <b>Почему выбирают нас:</b>\n"
        "— Отвечаем моментально ⏱️\n"
        "— Показываем выгоды 📈\n"
        "— Вовлекаем клиента в диалог 🎯\n"
        "— Всё понятно, просто и удобно 📱"
    )

# Отзывы
@router.message(F.text == "💬 Отзывы")
async def reviews_handler(message: Message):
    await message.answer(
        "✅ <b>Отзывы клиентов:</b>\n"
        "«Бот сам продавал за меня, круто!»\n"
        "«После запуска заявки пошли сразу»\n"
        "«Красиво оформлен, доверие с первых секунд»"
    )

# Чат с ботом
@router.message(F.text == "🧠 Чат с ботом")
async def chat_handler(message: Message):
    await message.answer("🧠 Привет! Что ты продаёшь или предлагаешь? Напиши, я помогу составить продающее сообщение!")

# Webhook
async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    dp.include_router(router)
    dp.startup.register(on_startup)

    app = web.Application()
    setup_application(app, dp, bot=bot)
    return app

if __name__ == "__main__":
    web.run_app(main(), host="0.0.0.0", port=8080)
