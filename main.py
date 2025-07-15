import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ParseMode, InputFile
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # оставлено

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot, storage=MemoryStorage())

class Form(StatesGroup):
    name = State()
    question = State()

# Главное меню
menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
menu.add("📍 Частые вопросы", "📝 Оставить заявку")
menu.add("❓ Задать вопрос", "💬 Отзывы")
menu.add("📸 Фото", "📞 Контакты")

# —– /start —–
@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    photo = InputFile("images/photo2.jpg")
    await bot.send_photo(
        message.chat.id,
        photo=photo,
        caption=(
            f"<b>Привет, {message.from_user.first_name}! Я — Элиан 🌸\n"
            "Ваш личный Telegram-ассистент с характером и теплом.</b>\n\n"
            "— Отвечаю за вас 24/7\n"
            "— Собираю заявки и напряга нет\n"
            "— Вожу диалог красиво и уважительно\n\n"
            "Нажмите нужную кнопку — и я уже на связи 😊"
        ),
        reply_markup=menu
    )

# —– FAQ —–
@dp.message_handler(lambda msg: msg.text == "📍 Частые вопросы")
async def faq(msg: types.Message):
    await msg.answer(
        "Часто спрашивают:\n"
        "• Какие боты вы делаете?\n"
        "• Сроки и стоимость?\n"
        "Оставьте вопрос — отвечу лично ✨"
    )

# —– Фото —–
@dp.message_handler(lambda msg: msg.text == "📸 Фото")
async def photos(msg: types.Message):
    await bot.send_photo(
        msg.chat.id,
        photo=InputFile("images/photo1.jpg"),
        caption="✨ Вот как я выгляжу с другой стороны"
    )

# —– Заявка —–
@dp.message_handler(lambda msg: msg.text == "📝 Оставить заявку")
async def leave_request(msg: types.Message):
    await Form.name.set()
    await msg.answer(
        "Расскажите чуть о себе:\n"
        "1. Имя\n"
        "2. Ваш проект или бизнес\n"
        "3. Что хотите автоматизировать\n\n"
        "Я запомню и передам 📝"
    )

@dp.message_handler(state=Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await Form.next()
    await message.answer("Опишите, пожалуйста, вашу задачу чуть подробнее:")

@dp.message_handler(state=Form.question)
async def process_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await bot.send_message(
        chat_id=OWNER_ID,
        text=(
            f"📥 Новая заявка от {data['name']}:\n"
            f"{message.text}"
        )
    )
    await message.answer("Спасибо, я все передала — разработчик скоро свяжется 💌")
    await state.finish()

# —– Отзывы —–
@dp.message_handler(lambda msg: msg.text == "💬 Отзывы")
async def reviews(msg: types.Message):
    await msg.answer("Отзывы появятся скоро. Но пока можете написать свой ✍️")

# —– Вопросы —–
@dp.message_handler(lambda msg: msg.text == "❓ Задать вопрос")
async def ask_question(msg: types.Message):
    await msg.answer("Пишите ваш вопрос, я с радостью отвечу 😊")

# —– Контакты —–
@dp.message_handler(lambda msg: msg.text == "📞 Контакты")
async def contacts(msg: types.Message):
    await msg.answer("Связаться с разработчиком можно вот так: @santafecode")

# —– fallback —–
@dp.message_handler()
async def fallback(msg: types.Message):
    await msg.reply("Пожалуйста, выберите одну из кнопок выше 👆")

if __name__ == "__main__":
    dp.start_polling(skip_updates=True)
