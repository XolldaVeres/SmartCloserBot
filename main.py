import logging
import json
from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import ParseMode, InputFile, ReplyKeyboardRemove
from aiogram.dispatcher.filters import Text
import os

# Переменные окружения
from dotenv import load_dotenv
load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot)

# Загрузка памяти
try:
    with open("memory.json", "r", encoding="utf-8") as file:
        memory = json.load(file)
except:
    memory = {}

# Меню
menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
menu.add("📍 Частые вопросы", "📝 Оставить заявку")
menu.add("❓ Задать вопрос", "💬 Отзывы")
menu.add("📸 Фото", "📞 Контакты")

# /start
@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    photo = InputFile("images/photo2.jpg")
    await bot.send_photo(message.chat.id, photo,
                         caption="<b>SmartCloserBot</b>\n\n"
                                 "<i>Telegram-ассистент нового поколения:</i>\n"
                                 "— Отвечает за вас 24/7\n"
                                 "— Представляет ваши услуги красиво\n"
                                 "— Собирает заявки по шаблону\n"
                                 "— Ведёт диалог как профессионал\n\n"
                                 "🔥 Подходит для продаж, консультаций и автоматизации общения",
                         reply_markup=menu)

# FAQ
@dp.message_handler(lambda message: message.text == "📍 Частые вопросы")
async def faq(message: types.Message):
    await message.answer("Частые вопросы:\n"
                         "— Какие типы ботов вы делаете?\n"
                         "— За сколько времени готово?\n"
                         "— Сколько стоит?\n\n"
                         "Если не нашли ответ — просто напишите мне ⤵️")

# Фото
@dp.message_handler(lambda message: message.text == "📸 Фото")
async def photo_gallery(message: types.Message):
    photo = InputFile("images/photo1.jpg")
    await bot.send_photo(message.chat.id, photo, caption="Ещё один взгляд на Элиан ✨")

# Оставить заявку
@dp.message_handler(lambda message: message.text == "📝 Оставить заявку")
async def leave_request(message: types.Message):
    await message.answer("Сэр, укажите пожалуйста:\n"
                         "1. Ваше имя\n"
                         "2. Чем занимается ваш бизнес\n"
                         "3. Что бы вы хотели автоматизировать\n\n"
                         "Я, Элиан, передам это напрямую моему разработчику 💡")

# Отзывы
@dp.message_handler(lambda message: message.text == "💬 Отзывы")
async def reviews(message: types.Message):
    await message.answer("📢 Реальные отзывы будут здесь скоро.\n"
                         "Пока вы можете оставить свой ✍️")

# Контакты
@dp.message_handler(lambda message: message.text == "📞 Контакты")
async def contacts(message: types.Message):
    await message.answer("📨 Связаться с разработчиком: @santafecode")

# Ответы на любые текстовые сообщения
@dp.message_handler()
async def handle_all(message: types.Message):
    user_id = str(message.from_user.id)
    text = message.text.strip()

    if text.lower() in ["привет", "здравствуйте", "хай"]:
        await message.reply("Здравствуйте, сэр. Чем могу быть полезна? 😊")
    else:
        await message.answer("Спасибо за сообщение, сэр. Я передам это моему разработчику 💼")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
