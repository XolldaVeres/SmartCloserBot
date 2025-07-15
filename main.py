import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ADMIN_ID = os.getenv("OWNER_ID")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

logging.basicConfig(level=logging.INFO)

class Form(StatesGroup):
    name = State()
    business = State()
    purpose = State()
    functions = State()
    contacts = State()
    media = State()

@dp.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✉️ Оставить заявку"), KeyboardButton(text="🔛 Посмотреть функции")],
            [KeyboardButton(text="📅 Контакты"), KeyboardButton(text="❤️ Отзывы")],
            [KeyboardButton(text="❓ Помощь")]
        ],
        resize_keyboard=True
    )
    await message.answer_photo(
        photo,
        caption=f"<b>✨ Здравствуйте, {message.from_user.first_name}!</b>\n\n"
                f"Меня зовут Элиан, я ваш Telegram-ассистент 📩\n"
                f"Я умею:\n"
                f"- Отвечать клиентам 24/7\n"
                f"- Принимать заявки и передавать их вам 💖\n"
                f"- Презентовать услуги и ваш бизнес\n"
                f"- Быстро вести клиентов в вашу команду 💚\n\n"
                f"Выберите, с чего хотите начать... или просто напишите мне 🥺",
        reply_markup=kb
    )

@dp.message(F.text == "✉️ Оставить заявку")
async def apply(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer(“❤️ Как я могу к вам обращаться?”)

@dp.message(Form.name)
async def ask_business(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("📝 Какой у вас бизнес или ниша?")

@dp.message(Form.business)
async def ask_purpose(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.purpose)
    await message.answer("Для чего вам бот? (например, заявки, поддержка, база клиентов)")

@dp.message(Form.purpose)
async def ask_functions(message: Message, state: FSMContext):
    await state.update_data(purpose=message.text)
    await state.set_state(Form.functions)
    await message.answer("Какие функции нужны? Пример: заявки, рассылка, автответ и т.д.")

@dp.message(Form.functions)
async def ask_contacts(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("🪧 Оставьте контакты для связи (Telegram, номер или сайт)")

@dp.message(Form.contacts)
async def ask_media(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📷 Прикрепите фото, видео или файлы (по желанию), и я передам всё 😊")

@dp.message(Form.media, F.photo | F.document | F.text)
async def submit(message: Message, state: FSMContext):
    data = await state.get_data()

    # Отправка администратору
    msg = (
        f"<b>✨ Новая заявка от {data['name']}:</b>\n"
        f"<b>Бизнес:</b> {data['business']}\n"
        f"<b>Цель:</b> {data['purpose']}\n"
        f"<b>Функции:</b> {data['functions']}\n"
        f"<b>Контакты:</b> {data['contacts']}"
    )
    await bot.send_message(chat_id=ADMIN_ID, text=msg)

    if message.photo:
        await bot.send_photo(chat_id=ADMIN_ID, photo=message.photo[-1].file_id)
    elif message.document:
        await bot.send_document(chat_id=ADMIN_ID, document=message.document.file_id)

    await message.answer("Спасибо! 😍 Я передала всё в команду! ❤️ Мы скоро свяжемся!")
    await state.clear()

if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
