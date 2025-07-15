import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram import Router

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

class Form(StatesGroup):
    name = State()
    business = State()
    purpose = State()
    features = State()
    contacts = State()
    media = State()

@router.message(commands=["start"])
async def cmd_start(message: types.Message):
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"✨ Привет, {message.from_user.first_name}! Я Элиан — ваш дружелюбный Telegram‑ассистент 📬\n\n"
        "Что умею:\n"
        "• Отвечаю 24/7\n"
        "• Принимаю заявки красиво и структурированно\n"
        "• Стараюсь быть живой частью вашей команды 🧩\n\n"
        "Выберите опцию или напишите просто сообщение — я рядом 💫"
    )
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("📩 Оставить заявку"))
    keyboard.add(KeyboardButton("💡 Посмотреть функции"), KeyboardButton("📞 Контакты"))
    keyboard.add(KeyboardButton("⭐ Отзывы"), KeyboardButton("❓ Помощь"))
    await bot.send_photo(message.chat.id, photo, caption=text, reply_markup=keyboard)

@router.message(F.text == "📩 Оставить заявку")
async def ask_name(message: types.Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("❤️ Как к вам можно обращаться?")

@router.message(Form.name)
async def ask_business(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("📄 Какой у вас бизнес или ниша?")

@router.message(Form.business)
async def ask_purpose(message: types.Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.purpose)
    await message.answer(
        "🔍 Какой бот вам нужен и для чего?\nНапример: приём заявок, поддержка клиентов, база данных."
    )

@router.message(Form.purpose)
async def ask_features(message: types.Message, state: FSMContext):
    await state.update_data(purpose=message.text)
    await state.set_state(Form.features)
    await message.answer(
        "🔢 Какие функции вы хотите?\nПример: заявки, рассылка, автосообщения, CRM и прочее."
    )

@router.message(Form.features)
async def ask_contacts(message: types.Message, state: FSMContext):
    await state.update_data(features=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📢 Оставьте контакт для связи: Telegram, номер телефона или сайт")

@router.message(Form.contacts)
async def ask_media(message: types.Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📷 Прикрепите фото, видео или другие файлы (по желанию)")

@router.message(Form.media)
async def finish_form(message: types.Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    text = (
        f"<b>Новая заявка:</b>\n"
        f"Имя: {data['name']}\n"
        f"Бизнес: {data['business']}\n"
        f"Цель: {data['purpose']}\n"
        f"Функции: {data['features']}\n"
        f"Контакты: {data['contacts']}\n"
        f"Медиа/Описание: {data['media']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await message.answer("Спасибо! Я передала всё в команду 💖 Мы скоро свяжемся!")
    await state.clear()

@router.message()
async def fallback(message: types.Message):
    await message.answer(f"Привет, {message.from_user.first_name}! Я рядом — расскажи, чем могу быть полезна 💡")

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
