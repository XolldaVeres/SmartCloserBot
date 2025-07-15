# SmartCloserBot — презентационный Telegram-бот с ИИ-ассистентом Элиан

from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart
import asyncio
import os
import openai

# Загрузка переменных окружения
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_CONTACT = "@CVmorion"

openai.api_key = OPENAI_API_KEY

# FSM состояния
class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    links = State()
    contact = State()

# Инициализация бота
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# Кнопки меню
menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="order")],
    [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask")],
    [InlineKeyboardButton(text="⭐ Отзывы", callback_data="reviews")],
    [InlineKeyboardButton(text="🖼️ Фото", callback_data="photo")],
    [InlineKeyboardButton(text="📞 Контакты", url=f"https://t.me/{OWNER_CONTACT.replace('@','')}")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="prices")],
])

# Стартовое сообщение с фото и кнопками
@dp.message(CommandStart())
async def start(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    caption = (
        "👋 Добро пожаловать, сэр!

"
        "Я — <b>Элиан</b>, ваша интеллектуальная Telegram-помощница 🤖✨\n"
        "Помогаю собирать заявки, отвечаю на вопросы и веду клиентов как настоящий профессионал.\n"
        "Создана специально для презентации и продаж услуг.\n\n"
        "📌 Нажмите кнопку ниже, чтобы оставить заявку, узнать цену или задать вопрос — я рядом!"
    )
    await message.answer_photo(photo, caption=caption, reply_markup=menu)

# Частые вопросы
@dp.callback_query(F.data == "faq")
async def faq(callback: types.CallbackQuery):
    await callback.message.answer("Здесь будут частые вопросы. Добавим позже.")

# Кнопка: Отзывы
@dp.callback_query(F.data == "reviews")
async def reviews(callback: types.CallbackQuery):
    await callback.message.answer("Отзывы скоро будут добавлены 📝")

# Кнопка: Фото
@dp.callback_query(F.data == "photo")
async def photo(callback: types.CallbackQuery):
    media = [
        FSInputFile("images/photo1.jpg"),
        FSInputFile("images/photo2.jpg"),
    ]
    for p in media:
        await callback.message.answer_photo(p)

# Кнопка: Услуги и цены
@dp.callback_query(F.data == "prices")
async def prices(callback: types.CallbackQuery):
    await callback.message.answer(
        "💰 Вот примеры услуг, которые я представляю:\n\n"
        "— 🤖 Бот-презентация: от 5 000 ₽\n"
        "— 📩 Бот-рассылка: от 10 000 ₽\n"
        "— 🧠 Бот-ассистент с ИИ: от 50 000 ₽\n"
        "— 🌐 Полный SmartCloserBot: 100 000 ₽ и выше.\n\n"
        "Выбирайте подходящее или нажмите ‘Оставить заявку’."
    )

# Кнопка: Контакты
@dp.callback_query(F.data == "ask")
async def ask(callback: types.CallbackQuery):
    await callback.message.answer(f"📩 Напишите сюда — {OWNER_CONTACT}, и я помогу вам лично!")

# Кнопка: Заявка — начало
@dp.callback_query(F.data == "order")
async def start_order(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут?")
    await state.set_state(Form.name)

@dp.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Какую услугу хотите получить? (например: бот-презентация, бот-рассылка, ассистент и т.д.)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какой у вас бюджет или желаемая цена?")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Сроки или дедлайн (если есть)?")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Можете прикрепить фото, видео, ТЗ или оставить пусто")
    await state.set_state(Form.media)

@dp.message(Form.media, F.photo | F.document | F.text)
async def get_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    await message.answer("Есть ли сайт, ссылки или соцсети?")
    await state.set_state(Form.links)

@dp.message(Form.links)
async def get_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("Как с вами связаться? (телеграм, почта, номер)")
    await state.set_state(Form.contact)

@dp.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    data = await state.update_data(contact=message.text)
    summary = data.get_data()
    text = (
        f"📥 Новая заявка от {summary['name']}\n"
        f"Услуга: {summary['service']}\nЦена: {summary['price']}\nСрок: {summary['deadline']}\n"
        f"Медиа/ТЗ: {summary['media']}\nСсылки: {summary['links']}\nКонтакты: {summary['contact']}"
    )
    await message.answer("Спасибо! Ваша заявка передана 🙌")
    await bot.send_message(chat_id=OWNER_CONTACT, text=text)
    await state.clear()

# Запуск
if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
