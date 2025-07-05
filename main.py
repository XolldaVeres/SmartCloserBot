import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.executor import start_webhook
import openai

logging.basicConfig(level=logging.INFO)

# Получаем переменные окружения
TOKEN = os.getenv("TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
WEBAPP_HOST = "0.0.0.0"
WEBAPP_PORT = int(os.getenv("PORT", default=8080))

openai.api_key = OPENAI_KEY

if not TOKEN:
    raise ValueError("Переменная окружения TOKEN не установлена!")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot)

# Кнопки
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton("🔍 Что ты умеешь?"), KeyboardButton("💡 Почему это круто?")],
        [KeyboardButton("🚀 Хочу себе такого!"), KeyboardButton("📅 Назначить встречу")],
        [KeyboardButton("✨ Премиум-режим"), KeyboardButton("💬 Спросить ассистента")],
    ],
    resize_keyboard=True
)

# Приветствие
@dp.message_handler(commands=["start"])
async def start_handler(message: types.Message):
    try:
        with open("images/2e90f34652a4071bf764822ee139f09d.jpg", "rb") as photo:
            await bot.send_photo(
                chat_id=message.chat.id,
                photo=photo,
                caption=(
                    "<b>Привет!</b> Я — <i>SmartCloser</i>, бот-презентация нового поколения.\n\n"
                    "🤖 Я умею продавать, обрабатывать возражения и вовлекать клиента.\n"
                    "<i>Смотри сам. Жми кнопки и вдохновляйся.</i>"
                ),
                reply_markup=keyboard
            )
    except Exception as e:
        await message.reply(f"Ошибка при загрузке изображения: {e}")

# Обработка кнопок
@dp.message_handler(lambda m: m.text in [
    "🔍 Что ты умеешь?",
    "💡 Почему это круто?",
    "🚀 Хочу себе такого!",
    "📅 Назначить встречу",
    "✨ Премиум-режим"
])
async def button_handler(message: types.Message):
    text = message.text
    if text == "🔍 Что ты умеешь?":
        await message.answer("Я веду диалоги, грею интерес и подталкиваю к покупке. Вживую, 24/7, без выходных 😌")
    elif text == "💡 Почему это круто?":
        await message.answer("Потому что я — бот-презентация. Показываю продукт, как будто это шоу. А клиенты это обожают.")
    elif text == "🚀 Хочу себе такого!":
        await message.answer("О, я уже чувствую твою решимость! Напиши, чем занимаешься — и я предложу формат.")
    elif text == "📅 Назначить встречу":
        await message.answer("Напиши удобное время — и я отправлю создателю. Он ласковый и всё объяснит ✨")
    elif text == "✨ Премиум-режим":
        await message.answer("Премиум-версия умеет говорить голосом, строить воронки и интегрироваться в CRM.\n\nХочешь узнать больше? Напиши: 'Премиум хочу'.")

# ChatGPT-ассистент
@dp.message_handler(lambda m: m.text not in ["/start"])
async def gpt_reply(message: types.Message):
    prompt = (
        f"Ты — ИИ SmartCloser. Отвечай умно, уверенно, флиртуй немного."
        f" Помоги клиенту захотеть такого же бота. Вопрос: {message.text}"
    )
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        reply = response.choices[0].message.content.strip()
        await message.answer(reply)
    except Exception as e:
        await message.reply(f"Ошибка обращения к ИИ: {e}")

# Webhook
async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    logging.warning("Отключаю вебхук...")
    await bot.delete_webhook()
    logging.warning("Пока!")

if __name__ == '__main__':
    start_webhook(
        dispatcher=dp,
        webhook_path="",
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host=WEBAPP_HOST,
        port=WEBAPP_PORT
    )
