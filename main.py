import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiohttp import web
import openai

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

if not TOKEN:
    raise ValueError("Переменная TOKEN не установлена!")
if not OPENAI_API_KEY:
    raise ValueError("Переменная OPENAI_API_KEY не установлена!")
if not WEBHOOK_URL:
    raise ValueError("Переменная WEBHOOK_URL не установлена!")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
openai.api_key = OPENAI_API_KEY

# Кнопки
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔍 Что ты умеешь?"), KeyboardButton(text="💡 Почему это круто?")],
        [KeyboardButton(text="🚀 Хочу себе такого!"), KeyboardButton(text="📅 Назначить встречу")],
        [KeyboardButton(text="💬 Спросить ассистента")]
    ],
    resize_keyboard=True
)

# Хендлер /start
@dp.message(commands=["start"])
async def cmd_start(message: types.Message):
    try:
        with open("images/2e90f34652a4071bf764822ee139f09d.jpg", "rb") as photo:
            await message.answer_photo(
                photo=photo,
                caption=(
                    "<b>Привет!</b> Я — <i>SmartCloser</i>, твой виртуальный ассистент-продавец.\n\n"
                    "🎯 Я не просто бот. Я — презентация, которая умеет:\n"
                    "• рассказывать\n• убеждать\n• подогревать клиента\n• доводить до заявки\n\n"
                    "Жми кнопки ниже и посмотри, как это работает."
                ),
                reply_markup=keyboard
            )
    except Exception as e:
        await message.answer(f"Ошибка при отправке фото: {e}")

# Хендлеры кнопок
@dp.message(lambda m: m.text in ["🔍 Что ты умеешь?", "💡 Почему это круто?", "🚀 Хочу себе такого!", "📅 Назначить встречу"])
async def on_button(message: types.Message):
    match message.text:
        case "🔍 Что ты умеешь?":
            await message.answer("Я веду умные диалоги, обрабатываю возражения и превращаю интерес в заявку.")
        case "💡 Почему это круто?":
            await message.answer("Потому что я показываю, как ИИ может продавать вместо людей. И делаю это красиво 😉")
        case "🚀 Хочу себе такого!":
            await message.answer("Потрясающе! Напиши, чем ты занимаешься — я помогу подобрать подход.")
        case "📅 Назначить встречу":
            await message.answer("Напиши удобное время — я передам создателю. Он добрый, не кусается 🫶")

# ChatGPT ответ
@dp.message()
async def gpt_reply(message: types.Message):
    prompt = f"Ты — ИИ SmartCloser. Твоя задача: отвечать умно, вежливо и с лёгким флиртом, убеждая купить такого же бота. Вопрос: {message.text}"
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        await message.answer(response.choices[0].message.content)
    except Exception as e:
        await message.answer(f"Ошибка OpenAI: {e}")

# Webhook-роуты
async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(app):
    await bot.delete_webhook()

app = web.Application()
app.on_startup.append(on_startup)
app.on_shutdown.append(on_shutdown)
app.router.add_route("POST", "/", dp.handler())

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    web.run_app(app, port=port)
