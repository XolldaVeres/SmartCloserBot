import logging
import os
import asyncio
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message
import openai

# Переменные окружения
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

# Состояния заявки
class RequestForm(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    links = State()
    contact = State()

# Кнопки
keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="💬 Задать вопрос", callback_data="ask_question")],
        [InlineKeyboardButton(text="⭐ Отзывы", callback_data="reviews")],
        [InlineKeyboardButton(text="📸 Фото", callback_data="photos")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
    ]
)

# Старт
@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    caption = (
        "👋 <b>Добро пожаловать, сэр!</b>\n\n"
        "Я — <b>Элиан</b>, ваш интеллектуальный Telegram-ассистент 🤖\n\n"
        "🌟 Я умею:\n"
        "• собирать заявки по шаблону\n"
        "• отвечать на любые вопросы\n"
        "• презентовать ваши услуги\n"
        "• запоминать клиентов и вести диалоги 🧠\n"
        "• работать без перерывов 24/7\n\n"
        "📌 Выберите, с чего начать. Я всегда рядом, сэр."
    )
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

# Ответы на кнопки
@router.callback_query(F.data == "faq")
async def faq(callback_query: types.CallbackQuery):
    await callback_query.message.answer("🧠 Я помогу вам с любыми заявками, вопросами, презентацией. Просто нажмите нужную кнопку ниже.")

@router.callback_query(F.data == "ask_question")
async def ask_question(callback_query: types.CallbackQuery):
    await callback_query.message.answer("💬 Сэр, задайте вопрос — я отвечу лично.")

@router.callback_query(F.data == "reviews")
async def reviews(callback_query: types.CallbackQuery):
    await callback_query.message.answer("⭐ Пока отзывов нет. Но вы можете быть первым!")

@router.callback_query(F.data == "photos")
async def photos(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📸 Фото скоро будут добавлены.")

@router.callback_query(F.data == "contacts")
async def contacts(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📞 Связаться со мной: +7 (925) 333-33-10")

# Заявка
@router.callback_query(F.data == "leave_request")
async def handle_request(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.message.answer("👤 Ваше имя?")
    await state.set_state(RequestForm.name)

@router.message(RequestForm.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("💼 Какую услугу хотите предложить? (Например: разработка сайта, продвижение, реклама...)")
    await state.set_state(RequestForm.service)

@router.message(RequestForm.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("💰 Какая примерная стоимость или бюджет?")
    await state.set_state(RequestForm.price)

@router.message(RequestForm.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("🕓 В какие сроки хотите выполнить?")
    await state.set_state(RequestForm.deadline)

@router.message(RequestForm.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📎 Прикрепите фото/видео или напишите 'нет'")
    await state.set_state(RequestForm.media)

@router.message(RequestForm.media)
async def get_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    await message.answer("🌐 Есть ли ссылки на проект или материалы?")
    await state.set_state(RequestForm.links)

@router.message(RequestForm.links)
async def get_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("📞 Оставьте номер телефона или Telegram для связи.")
    await state.set_state(RequestForm.contact)

@router.message(RequestForm.contact)
async def get_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()

    result = (
        "📩 Новая заявка:\n\n"
        f"👤 Имя: {data['name']}\n"
        f"💼 Услуга: {data['service']}\n"
        f"💰 Цена: {data['price']}\n"
        f"🕓 Сроки: {data['deadline']}\n"
        f"📎 Медиа: {data['media']}\n"
        f"🌐 Ссылки: {data['links']}\n"
        f"📞 Контакты: {data['contact']}"
    )

    await bot.send_message(chat_id=OWNER_ID, text=result)
    await message.answer("✅ Заявка принята, сэр! Я всё передал. Спасибо.")
    await state.clear()

# ИИ-ответ
@router.message(F.text)
async def handle_text(message: Message):
    user_input = message.text
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "Ты Telegram-ассистент по имени Элиан. Обращайся к собеседнику как 'сэр', отвечай полезно, профессионально, но с теплом."},
                {"role": "user", "content": user_input}
            ]
        )
        answer = response.choices[0].message.content
        await message.answer(answer)
    except Exception:
        await message.answer("⚠️ Сейчас не могу ответить. Попробуйте позже.")

# Запуск
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
