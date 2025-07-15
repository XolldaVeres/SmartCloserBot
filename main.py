import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import openai
from dotenv import load_dotenv

# Загрузка переменных
load_dotenv()
BOT_TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Настройки
logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai.api_key = OPENAI_API_KEY

# Состояния для заявки
class Form(StatesGroup):
    business_type = State()
    bot_goal = State()
    contact = State()

# Стартовое сообщение с фото и кнопками
@dp.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Оставить заявку")],
            [KeyboardButton(text="🎯 Примеры ботов"), KeyboardButton(text="💬 Задать вопрос")],
            [KeyboardButton(text="📎 Связаться с разработчиком"), KeyboardButton(text="💡 Узнать цену")]
        ],
        resize_keyboard=True
    )

    caption = (
        "<b>✨ Здравствуйте, сэр!</b>\n\n"
        "Меня зовут <b>Элиан</b>, я ваш Telegram-ассистент 💌\n"
        "Я умею:\n"
        "• Отвечать клиентам 24/7\n"
        "• Принимать заявки и передавать вам\n"
        "• Красиво презентовать услуги или бизнес\n"
        "• Быть живой и уютной частью команды 🧠❤️\n\n"
        "Выберите, с чего хотите начать, или просто напишите мне 🥰"
    )

    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

# Заявка — запуск формы
@dp.message(F.text.regexp(r"(заявк|Оставить заявку)"))
async def start_form(message: Message, state: FSMContext):
    await state.set_state(Form.business_type)
    await message.answer("1️⃣ К какому бизнесу нужен бот? (напр.: магазин, курс, агентство)")

@dp.message(Form.business_type)
async def form_step_1(message: Message, state: FSMContext):
    await state.update_data(business_type=message.text)
    await state.set_state(Form.bot_goal)
    await message.answer("2️⃣ Какие задачи бот должен решать? (напр.: заявки, чат, FAQ)")

@dp.message(Form.bot_goal)
async def form_step_2(message: Message, state: FSMContext):
    await state.update_data(bot_goal=message.text)
    await state.set_state(Form.contact)
    await message.answer("3️⃣ Ваш контакт: Telegram @ или телефон/email")

@dp.message(Form.contact)
async def form_complete(message: Message, state: FSMContext):
    data = await state.update_data(contact=message.text).get_data()
    summary = (
        f"<b>📌 Новая заявка</b>\n"
        f"🏢 Бизнес: {data['business_type']}\n"
        f"🎯 Задачи: {data['bot_goal']}\n"
        f"📱 Контакт: {data['contact']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=summary)
    await message.answer("✅ Спасибо! Заявка отправлена — с вами свяжутся.")
    await state.clear()

# Заглушка — примерная логика ответов
@dp.message(F.text.in_({
    "🎯 Примеры ботов",
    "💬 Задать вопрос",
    "📎 Связаться с разработчиком",
    "💡 Узнать цену"
}))
async def menu_response(message: Message):
    responses = {
        "🎯 Примеры ботов": "📌 Пример: Telegram-ассистент с ИИ, заявки, CRM — от 40K₽. Хочешь видео — напиши 🎥",
        "💬 Задать вопрос": "🧠 Задай любой вопрос, я постараюсь помочь как могу!",
        "📎 Связаться с разработчиком": "📲 Пиши напрямую: @your_username",
        "💡 Узнать цену": "💸 Стоимость от 5K до 150K₽ — зависит от задач. Напиши, что тебе нужно!"
    }
    await message.answer(responses.get(message.text, "Я тебя слушаю 💭"))

# Свободный диалог через OpenAI
@dp.message()
async def fallback(message: Message):
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": message.text}],
            max_tokens=60, temperature=0.7
        )
        answer = resp.choices[0].message.content
    except Exception:
        answer = "Если хочешь оставить заявку — напиши \"заявка\" 😊"
    await message.answer(answer)

# Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
