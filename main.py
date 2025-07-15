import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.utils.executor import start_polling
from aiogram.types import ParseMode, InputFile
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from dotenv import load_dotenv

# Загрузка env переменных
load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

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

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    photo = InputFile("images/photo2.jpg")
    await bot.send_photo(
        message.chat.id,
        photo=photo,
        caption=(
            "<b>Элиан — ваш Telegram-ассистент с характером и умом 💼🌟</b>\n\n"
            "— Отвечаю за вас 24/7\n"
            "— Презентую услуги красиво\n"
            "— Собираю заявки по шаблону\n"
            "— Веду диалог профессионально\n\n"
            "🔥 Подходит для продаж, консультаций и автоматизации.")
        ,
        reply_markup=menu
    )

@dp.message_handler(lambda msg: msg.text == "📍 Частые вопросы")
async def faq(msg: types.Message):
    await msg.answer(
        "📍 <b>Частые вопросы:</b>\n"
        "— Какие типы ботов вы создаёте?\n"
        "— За сколько времени готово?\n"
        "— Сколько стоит?\n\n"
        "Напишите мне ⤵️"
    )

@dp.message_handler(lambda msg: msg.text == "📸 Фото")
async def photos(msg: types.Message):
    photo = InputFile("images/photo1.jpg")
    await bot.send_photo(msg.chat.id, photo=photo, caption="✨ Взгляд на Элиан с другой стороны")

@dp.message_handler(lambda msg: msg.text == "📝 Оставить заявку")
async def leave_request(msg: types.Message):
    await Form.name.set()
    await msg.answer(
        "Укажите, пожалуйста:\n"
        "1. Ваше имя\n"
        "2. Чем занимается ваш бизнес\n"
        "3. Что хотите автоматизировать\n\n"
        "Я, Элиан, передам это разработчику 💡"
    )

@dp.message_handler(state=Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await Form.next()
    await message.answer("Опишите вашу задачу подробней, сэр:")

@dp.message_handler(state=Form.question)
async def process_question(message: types.Message, state: FSMContext):
    data = await state.get_data()
    name = data['name']
    question = message.text
    text = f"📥 <b>Новая заявка</b>\nИмя: {name}\nЗадача: {question}"
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await message.answer("Спасибо, сэр. Ваша заявка отправлена 💌")
    await state.finish()

@dp.message_handler(lambda msg: msg.text == "💬 Отзывы")
async def reviews(msg: types.Message):
    await msg.answer("Отзывы появятся скоро. А пока — оставьте свой ✍️")

@dp.message_handler(lambda msg: msg.text == "❓ Задать вопрос")
async def ask_question(msg: types.Message):
    await msg.answer("Напишите ваш вопрос, сэр. Элиан ответит с теплотой 😊")

@dp.message_handler(lambda msg: msg.text == "📞 Контакты")
async def contacts(msg: types.Message):
    await msg.answer("📨 Связь с разработчиком: @santafecode")

@dp.message_handler()
async def fallback(msg: types.Message):
    await msg.reply("Извините, сэр. Я понимаю только кнопки. Выберите нужную сверху 👆")

if __name__ == "__main__":
    start_polling(dp, skip_updates=True)
