import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    Message,
    InputMediaPhoto
)
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_USERNAME = os.getenv("OWNER_USERNAME")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
logging.basicConfig(level=logging.INFO)

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    links = State()
    contact = State()

start_buttons = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
        [InlineKeyboardButton(text="📸 Фото", callback_data="photo")],
        [InlineKeyboardButton(text="⭐ Отзывы", callback_data="reviews")],
        [InlineKeyboardButton(text="💬 Задать вопрос", callback_data="ask")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="request")],
    ]
)

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    caption = (
        "👋 Добро пожаловать, сэр!\n\n"
        "Я — <b>Элиан</b>, ваш интеллектуальный Telegram-ассистент 🤖\n"
        "Помогаю собирать заявки, отвечаю на вопросы и веду клиентов как профессионал 🧠✨\n\n"
        "🧩 Умею создавать и продавать ботов за 5–150 тыс. ₽:\n"
        "• Боты-презентации (5–10 тыс. ₽)\n"
        "• Боты-рассылки (10–20 тыс. ₽)\n"
        "• Умные ассистенты с ИИ (50–150 тыс. ₽)\n\n"
        "📌 Нажмите кнопку ниже, чтобы задать вопрос или оставить заявку. Я всегда рядом 💼"
    )
    with open(photo_path, "rb") as photo:
        await message.answer_photo(photo=photo, caption=caption, reply_markup=start_buttons)

@dp.callback_query(lambda c: c.data == "faq")
async def faq(callback: types.CallbackQuery):
    await callback.message.answer(
        "💡 Я могу:\n"
        "1. Представить ваш продукт красиво\n"
        "2. Помочь продавать 24/7\n"
        "3. Объяснять клиентам, зачем им это\n"
        "4. Собирать заявки и направлять вам\n\n"
        "Попробуйте — и убедитесь сами!"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "photo")
async def send_photos(callback: types.CallbackQuery):
    media = [
        InputMediaPhoto(media=types.FSInputFile("images/photo1.jpg")),
        InputMediaPhoto(media=types.FSInputFile("images/photo2.jpg"))
    ]
    await callback.message.answer_media_group(media)
    await callback.answer()

@dp.callback_query(lambda c: c.data == "reviews")
async def reviews(callback: types.CallbackQuery):
    await callback.message.answer("🗣 Скоро здесь появятся отзывы довольных клиентов!")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "ask")
async def ask_question(callback: types.CallbackQuery):
    await callback.message.answer("✉️ Просто напишите свой вопрос, и я постараюсь помочь.")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "contacts")
async def show_contacts(callback: types.CallbackQuery):
    await callback.message.answer(f"📩 Свяжитесь со мной в Telegram: {OWNER_USERNAME}")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "request")
async def request_form(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("🤝 Отлично! Давайте оформим вашу заявку.")
    await callback.message.answer("1️⃣ Как вас зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("2️⃣ Какой бот вы хотите? (Например: бот для заказов, рассылки, презентации...)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def form_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("3️⃣ Какой желаемый бюджет? (например: до 10 тыс. ₽, 20–50 тыс. ₽...)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def form_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("4️⃣ Когда нужно запустить? (пример: в течение 5 дней)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def form_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("5️⃣ Пришлите фото/видео/логотип (если есть) или нажмите «Пропустить».")
    await state.set_state(Form.media)

@dp.message(Form.media)
async def form_media(message: Message, state: FSMContext):
    if message.photo or message.video:
        await state.update_data(media="Прикреплён файл")
    else:
        await state.update_data(media="Нет")
    await message.answer("6️⃣ Укажите ссылки (например: сайт, соцсети) или напишите 'нет'")
    await state.set_state(Form.links)

@dp.message(Form.links)
async def form_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("7️⃣ Как с вами связаться? (номер, @username или email)")
    await state.set_state(Form.contact)

@dp.message(Form.contact)
async def form_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()
    summary = (
        f"📩 <b>Новая заявка:</b>\n"
        f"👤 Имя: {data['name']}\n"
        f"💼 Бот: {data['service']}\n"
        f"💰 Бюджет: {data['price']}\n"
        f"⏰ Сроки: {data['deadline']}\n"
        f"📎 Медиа: {data['media']}\n"
        f"🔗 Ссылки: {data['links']}\n"
        f"📞 Контакты: {data['contact']}"
    )
    await message.answer("✅ Спасибо! Заявка отправлена.")
    await bot.send_message(chat_id=message.chat.id, text=summary)
    await state.clear()
