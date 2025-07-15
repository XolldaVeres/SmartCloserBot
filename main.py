import os
import logging
import re
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputFile
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

BOT_TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# 🧠 Состояния заявки
class RequestForm(StatesGroup):
    name = State()
    business = State()
    goal = State()
    audience = State()
    functions = State()
    budget = State()

def is_gibberish(text: str) -> bool:
    text = text.strip().lower()
    if not re.search(r'[а-яa-z]', text):
        return True
    if len(text) < 2 or re.fullmatch(r'[^\w\s]+', text):
        return True
    bad_samples = ["цук", "йцук", "sdf", "dfg", "ааа", "ффф", "test", "тест", "123", "dfgh", "ывы", "ава", "qwe"]
    return text in bad_samples

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/CVmorion")]
    ])

@dp.message(CommandStart())
async def cmd_start(message: Message):
    caption = (
        "👋 <b>Привет! Я SmartCloser 🤖</b>\n\n"
        "Создаю умных Telegram-ботов, которые:\n"
        "🧲 Продают и отвечают 24/7\n"
        "🌟 Развлекают и помогают клиентам\n"
        "⚙️ Автоматизируют заявки и консультации\n"
        "📈 Увеличивают вовлечённость и продажи\n\n"
        "👇 Выбери, что тебе интересно:"
    )
    photo = InputFile("images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback_query: CallbackQuery):
    text = (
        "💰 <b>Цены и услуги:</b>\n\n"
        "🤖 Бот-презентация — от <b>5 000 ₽</b>\n"
        "🧠 Бот с ИИ-ассистентом — от <b>10 000 ₽</b>\n"
        "📬 Сбор заявок, рассылка — от <b>15 000 ₽</b>\n"
        "🧩 Индивидуально под ключ — от <b>30 000 ₽</b>\n\n"
        "🔹 Всё обсуждаемо — просто напиши!"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "show_usage")
async def show_usage(callback_query: CallbackQuery):
    text = (
        "📍 <b>Боты подходят для:</b>\n\n"
        "🛍 Продаж и онлайн-заявок\n"
        "🎓 Обучающих воронок и курсов\n"
        "📢 Презентации продуктов и услуг\n"
        "🤖 Автоответов в группах\n"
        "🎯 Консультаций и поддержки клиентов"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback_query: CallbackQuery):
    await callback_query.message.answer("💬 Напиши любой вопрос — я постараюсь ответить по делу и по-дружески!")

@dp.callback_query(F.data == "leave_request")
async def leave_request(callback_query: CallbackQuery, state: FSMContext):
    await callback_query.message.answer("✍️ Как тебя зовут?")
    await state.set_state(RequestForm.name)

@dp.message(RequestForm.name)
async def request_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🏢 Чем ты занимаешься или в какой сфере работаешь?")
    await state.set_state(RequestForm.business)

@dp.message(RequestForm.business)
async def request_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await message.answer("🎯 Какая главная цель бота?")
    await state.set_state(RequestForm.goal)

@dp.message(RequestForm.goal)
async def request_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await message.answer("👥 Кто твоя аудитория?")
    await state.set_state(RequestForm.audience)

@dp.message(RequestForm.audience)
async def request_audience(message: Message, state: FSMContext):
    await state.update_data(audience=message.text)
    await message.answer("⚙️ Какие функции ты хочешь видеть в боте?")
    await state.set_state(RequestForm.functions)

@dp.message(RequestForm.functions)
async def request_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await message.answer("💸 Примерный бюджет или диапазон?")
    await state.set_state(RequestForm.budget)

@dp.message(RequestForm.budget)
async def request_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    data = await state.get_data()

    summary = (
        f"📩 <b>Новая заявка от @{message.from_user.username or 'без username'}:</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"🏢 Сфера: {data['business']}\n"
        f"🎯 Цель: {data['goal']}\n"
        f"👥 Аудитория: {data['audience']}\n"
        f"⚙️ Функции: {data['functions']}\n"
        f"💸 Бюджет: {data['budget']}"
    )

    await bot.send_message(chat_id=OWNER_ID, text=summary)
    await message.answer("✅ Спасибо! Я передал заявку разработчику. Он скоро свяжется с тобой 🙌")
    await state.clear()

@dp.message()
async def fallback(message: Message):
    if is_gibberish(message.text):
        await message.answer("🤔 Кажется, это что-то непонятное. Попробуй иначе.")
        return
    await message.answer("💬 Я пока не такой умный — просто нажми кнопку или оставь заявку!")

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
