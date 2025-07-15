import logging
import os
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.markdown import hbold
from aiogram.fsm.storage.memory import MemoryStorage
import openai

TOKEN = os.getenv("TOKEN")
openai.api_key = os.getenv("OPENAI_API_KEY")

dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    links = State()
    photo = State()
    video = State()
    contact = State()

@router.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    ])
    try:
        photo = InputFile("images/photo1.jpg")
        caption = (
            "<b>✨ Telegram-ассистент Элиан</b>\n\n"
            "Я умный помощник, который:\n"
            "— 📌 Представляет ваш продукт или услугу\n"
            "— 🧠 Отвечает на вопросы 24/7 через ИИ\n"
            "— 📝 Собирает заявки без потерь\n"
            "— 📷 Показывает фото и видео\n"
            "— 🧩 Легко настраивается под любую нишу\n\n"
            "<i>Готова помочь уже сейчас ↓</i>"
        )
        await message.answer_photo(photo=photo, caption=caption, reply_markup=kb)
    except Exception as e:
        await message.answer("⚠️ Ошибка при загрузке фото.\n" + str(e))

@router.callback_query(F.data == "start_form")
async def start_form(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Как вас зовут? (пример: Алексей)")
    await callback.answer()

@router.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.service)
    await message.answer("Какая услуга или товар? (пример: сайт под ключ)")

@router.message(Form.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await state.set_state(Form.price)
    await message.answer("Какой бюджет? (пример: до 100 тыс)")

@router.message(Form.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await state.set_state(Form.deadline)
    await message.answer("Когда нужно сделать? (пример: до 1 августа)")

@router.message(Form.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await state.set_state(Form.links)
    await message.answer("Есть ссылки, примеры или сайт? (если нет — напишите 'нет')")

@router.message(Form.links)
async def get_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await state.set_state(Form.photo)
    await message.answer("Можете отправить фото? (можно пропустить)")

@router.message(Form.photo)
async def get_photo(message: Message, state: FSMContext):
    if message.photo:
        file_id = message.photo[-1].file_id
        await state.update_data(photo=file_id)
    await state.set_state(Form.video)
    await message.answer("А видео есть? (можно пропустить)")

@router.message(Form.video)
async def get_video(message: Message, state: FSMContext):
    if message.video:
        file_id = message.video.file_id
        await state.update_data(video=file_id)
    await state.set_state(Form.contact)
    await message.answer("Оставьте контакт (телефон или @username)")

@router.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()
    text = (
        f"📩 Новая заявка:\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🔧 Услуга: {data.get('service')}\n"
        f"💰 Бюджет: {data.get('price')}\n"
        f"⏰ Сроки: {data.get('deadline')}\n"
        f"🔗 Ссылки: {data.get('links')}\n"
        f"📞 Контакт: {data.get('contact')}"
    )
    await message.answer(text)
    await state.clear()

@router.callback_query(F.data == "chat")
async def chat_mode(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Готова поболтать 🧠 Просто напишите свой вопрос!")
    await callback.answer()

@router.message()
async def ai_chat(message: Message):
    if len(message.text.strip()) < 3:
        return await message.answer("Напишите, пожалуйста, чуть подробнее 🧩")
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты Элиан — тёплый, женственный, умный Telegram-ассистент, говоришь уважительно, как с боссом. Помогаешь, не навязываешь."},
                {"role": "user", "content": message.text},
            ]
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception as e:
        await message.answer("⚠️ Не получилось получить ответ от Элиан. Попробуйте позже.")
