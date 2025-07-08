from aiogram import Bot, Dispatcher, types
from aiogram.enums.parse_mode import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import os
import logging

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# Вовлечение + первое сообщение
@dp.message(commands=["start"])
async def start_handler(message: types.Message):
    await message.answer("""
<b>🔥 Привет! Я Telegram-бот-презентация, который продаёт за тебя 24/7!</b> 🤖💰

⚡ Я:
✅ мгновенно отвечаю клиентам
✅ показываю фото и видео 📸🎥
✅ подогреваю интерес 🧠
✅ веду к покупке через диалог 💬
✅ сохраняю заявки и веду базу 📊

🎯 Хочешь увидеть в деле? Напиши или нажми кнопку 👇
    """, reply_markup=types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Показать демо 🚀")]],
        resize_keyboard=True
    ))

# Демо кнопка
@dp.message(lambda m: m.text == "Показать демо 🚀")
async def demo_handler(message: types.Message):
    photo = FSInputFile("media/demo.jpg")
    video = FSInputFile("media/demo.mp4")

    await message.answer_photo(photo, caption="📸 <b>Вот так я показываю ваш товар или услугу!</b>")
    await message.answer_video(video, caption="🎥 <b>А вот видео — живое, понятно и вовлекает!</b>")

    await message.answer("""
💬 Клиенты не просто смотрят, а взаимодействуют со мной. 
Я веду диалог, вовлекаю, подсказываю и подогреваю интерес 🔥

📦 Примеры функций:
- Кнопки с выбором
- Запись на консультацию
- Отправка заявки в таблицу
- Интеграция с CRM
- ИИ-ассистент с OpenAI 🧠

🧩 <b>Бот может стать вашим ассистентом, продавцом и презентацией в одном!</b>
    """)

    await message.answer("Отзывы и примеры 👇\nhttps://t.me/your_portfolio_channel")

# Запуск
async def on_startup(bot):
    await bot.set_webhook(WEBHOOK_URL)

async def main():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
    setup_application(app, dp, bot=bot)
    await on_startup(bot)
    return app

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    web.run_app(main(), host="0.0.0.0", port=8080)
