import logging
import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import Router

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    contact = State()

@router.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    text = (
        "👋 Добро пожаловать, босс!\n\n"
        "Я Элиан — ваш персональный Telegram-ассистент. Я могу:\n"
        "• 📦 Представить ваши товары/услуги\n"
        "• 💬 Отвечать на вопросы клиентов 24/7\n"
        "• 🧠 Давать советы с помощью ИИ\n"
        "• 📊 Собирать заявки и данные\n\n"
        "👇 Нажмите кнопку, чтобы оставить заявку"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="collect")],
        [InlineKeyboardButton(text="🤖 Хочу такого же", url="https://t.me/SmartCloserBot")]
    ])
    photo_path = "images/photo1.jpg"
    try:
        with open(photo_path, "rb") as photo:
            await message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    except Exception as e:
        await message.answer("⚠️ Ошибка при загрузке фото. " + str(e))
        await message.answer(text, reply_markup=kb)

@router.callback_query(F.data == "collect")
async def start_form(call, state: FSMContext):
    await call.message.answer("Как мне к вам обращаться, босс? (Ваше имя или ник)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Какую услугу хотите? (Например: бот-презентация, бот для заявок...)")
    await state.set_state(Form.service)

@router.message(Form.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какой примерный бюджет, босс? (в рублях, например: 15 000)")
    await state.set_state(Form.price)

@router.message(Form.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Когда нужно запустить? (например: в течение недели)")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Оставьте контакт для связи (номер, Telegram, e-mail)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()
    summary = (
        f"<b>Новая заявка от клиента:</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"💼 Услуга: {data['service']}\n"
        f"💰 Бюджет: {data['price']}₽\n"
        f"⏱ Срок: {data['deadline']}\n"
        f"📞 Контакт: {data['contact']}"
    )
    await message.answer("Спасибо, босс! Я записала всё и передаю заявку. Скоро с вами свяжутся 💼")
    if OWNER_ID:
        try:
            await bot.send_message(chat_id=int(OWNER_ID), text=summary)
        except Exception as e:
            await message.answer("⚠️ Ошибка при отправке заявки владельцу.")
    await state.clear()

dp.include_router(router)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
