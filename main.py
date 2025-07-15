import logging
import os
from aiogram import Bot, Dispatcher, Router, types, F
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.client.default import DefaultBotProperties
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

logging.basicConfig(level=logging.INFO)
client = OpenAI(api_key=OPENAI_API_KEY)

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    links = State()
    contact = State()

@router.message(F.text == "/start")
async def start(message: types.Message, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 Почему со мной легко", callback_data="why")],
        [InlineKeyboardButton(text="✍️ Есть вопрос — задай", callback_data="ask")],
        [InlineKeyboardButton(text="📸 Примеры фото", callback_data="photo")],
        [InlineKeyboardButton(text="🚀 Хочу такого же", callback_data="same")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="form")]
    ])

    try:
        photo = FSInputFile("images/photo1.jpg")
        text = (
            "<b>SmartCloser</b> — ваш умный Telegram-ассистент 🧠\n\n"
            "Я помогу продать услугу или товар ✨ 24/7, соберу заявки, объясню клиенту плюсы и подам всё как профи.\n\n"
            "✅ Умею:\n"
            "— Отвечать на вопросы (AI)\n"
            "— Подсказывать и вовлекать\n"
            "— Принимать заказы\n"
            "— Демонстрировать кейсы\n"
            "— Запоминать предпочтения (в будущем)\n\n"
            "📍 Давайте сделаем первый шаг!"
        )
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    except Exception as e:
        await message.answer("⚠️ Ошибка при загрузке фото. " + str(e))

@router.callback_query(F.data == "form")
async def form_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как мне к вам обращаться, босс? (Ваше имя или имя компании)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Что за услуга или товар? (Например: Лэндинг под ключ)")
    await state.set_state(Form.service)

@router.message(Form.service)
async def get_service(message: types.Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какая примерная цена? (Пример: от 30 000 ₽)")
    await state.set_state(Form.price)

@router.message(Form.price)
async def get_price(message: types.Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Сроки выполнения или дедлайн? (Пример: до конца месяца)")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def get_deadline(message: types.Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Прикрепите фото/видео (или пропустите)")
    await state.set_state(Form.media)

@router.message(Form.media, F.photo | F.video)
async def get_media(message: types.Message, state: FSMContext):
    media_id = message.photo[-1].file_id if message.photo else message.video.file_id
    await state.update_data(media=media_id)
    await message.answer("Есть ссылки на проекты, соцсети или сайт? (Можно пропустить)")
    await state.set_state(Form.links)

@router.message(Form.media)
async def skip_media(message: types.Message, state: FSMContext):
    await state.update_data(media=None)
    await message.answer("Есть ссылки на проекты, соцсети или сайт? (Можно пропустить)")
    await state.set_state(Form.links)

@router.message(Form.links)
async def get_links(message: types.Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("Как с вами связаться? (Телефон, почта или username)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def get_contact(message: types.Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()

    response = (
        f"✅ Новая заявка:\n"
        f"👤 Имя: {data.get('name')}\n"
        f"📦 Услуга: {data.get('service')}\n"
        f"💸 Цена: {data.get('price')}\n"
        f"⏳ Сроки: {data.get('deadline')}\n"
        f"🔗 Ссылки: {data.get('links')}\n"
        f"📞 Контакты: {data.get('contact')}"
    )

    if data.get("media"):
        await message.answer_photo(photo=data["media"], caption=response)
    else:
        await message.answer(response)

    await state.clear()

@router.message()
async def ai_reply(message: types.Message):
    if len(message.text) < 2:
        return

    prompt = (
        "Ты — Telegram-ассистент Элиан. Отвечай тепло, уверенно и уважительно, называя собеседника 'босс'. "
        "Ты умеешь вести диалог, объяснять преимущества, вовлекать в общение, кратко и по делу."
        "Если вопрос не по теме — вежливо отвечай, но перенаправляй к заявке или полезным кнопкам."
        f"Вопрос от пользователя: {message.text}"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300
        )
        reply = response.choices[0].message.content.strip()
        await message.answer(reply)
    except Exception as e:
        await message.answer("🤖 Сейчас временно не могу ответить. Попробуй позже.")
