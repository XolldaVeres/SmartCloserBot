import os
import openai
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, FSInputFile, CallbackQuery
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY

keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🧠 Что умеет бот", callback_data="features")],
    [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📸 Примеры фото", callback_data="photos")],
    [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="request")]
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await message.answer_photo(
            photo=FSInputFile(photo_path),
            caption=(
                "🤖 <b>Я — Элиан</b>, Telegram-бот, который продаёт 💼\n\n"
                "📍 Умею:\n"
                "• Отвечать клиентам 24/7\n"
                "• Делать рассылки, показывать примеры\n"
                "• Принимать заявки, вести презентацию\n"
                "• Автоматизировать воронки продаж\n\n"
                "🧠 Я ваш ассистент, вы — босс.\n"
                "Нажмите на кнопку и проверьте сами 👇"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer("⚠️ Стартовое фото не найдено. Добавьте в images/photo1.jpg")
@router.callback_query(F.data == "features")
async def features(callback: CallbackQuery):
    await callback.message.answer(
        "⚙️ Я умею:\n"
        "• Автоответы и ИИ-диалоги\n"
        "• Продажи и презентации\n"
        "• Сбор и обработка заявок\n"
        "• Работа как мини-сайт и визитка\n"
        "• Упаковка бизнеса под ключ"
    )

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💼 Цены:\n\n"
        "• Простой бот — от 5 000 ₽\n"
        "• С ИИ и заявками — от 10 000 ₽\n"
        "• С воронками и CRM — от 20 000 ₽"
    )

@router.callback_query(F.data == "photos")
async def photos(callback: CallbackQuery):
    await callback.message.answer("📸 Пока нет примеров. Добавьте фото в images/, если нужно.")

@router.message()
async def gpt_answer(message: Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": (
                    "Ты — Элиан, ИИ-ассистентка. Обращайся уважительно, называй клиента 'босс'. "
                    "Отвечай по делу, с тоном уверенной помощницы. Помоги выбрать бота, покажи сильные стороны."
                )},
                {"role": "user", "content": message.text}
            ],
            temperature=0.7,
            max_tokens=500
        )
        await message.answer(response.choices[0].message.content.strip())
    except:
        await message.answer("⚠️ Сейчас не могу ответить. Попробуйте позже.")

class Form(StatesGroup):
    name = State()
    task = State()
    price = State()
    deadline = State()
    contact = State()

@router.callback_query(F.data == "request")
async def handle_request(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📛 Ваше имя или компания?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("💼 Что должен делать бот? (напр: заявки, консультации, продажи)")
    await state.set_state(Form.task)

@router.message(Form.task)
async def form_task(message: Message, state: FSMContext):
    await state.update_data(task=message.text)
    await message.answer("💰 Бюджет? (напр: до 10 000 ₽ / обсуждается)")
    await state.set_state(Form.price)

@router.message(Form.price)
async def form_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("⏳ Когда нужен бот? (напр: срочно / в течение недели)")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def form_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📞 Как с вами связаться? (телефон, @username)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.answer(
        f"✅ <b>Заявка от клиента</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"📌 Задача: {data['task']}\n"
        f"💰 Бюджет: {data['price']}\n"
        f"⏳ Сроки: {data['deadline']}\n"
        f"📞 Контакт: {message.text}"
    )
    await state.clear()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
