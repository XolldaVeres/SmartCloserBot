import os, json, asyncio, re
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import gspread, openai, pytz

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = json.loads(os.getenv("CREDENTIALS_JSON"))

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(CREDENTIALS_JSON)
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_app = sheet.worksheet("Заявки")
sheet_memory = sheet.worksheet("\u041fамять")
sheet_schedule = sheet.worksheet("\u0420асписание")
sheet_chat = sheet.worksheet("\u0427ат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Заявка", callback_data="start_form")],
    [InlineKeyboardButton(text="❓ Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🦾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я — Элиан, твой AI-ассистент по Telegram-ботам. Я вдохновляю, мотивирую и поддерживаю.\n\n"
        "Хочешь пробнуть свой бизнес? Поговорим :)"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "faq")
async def faq(callback: CallbackQuery):
    await callback.message.answer("💬 Задай вопрос — я подскажу по тарифам, срокам, выгодам и как бот поможет твоему бизнесу!")

@router.callback_query(F.data == "feedback")
async def feedback(callback: CallbackQuery):
    await callback.message.answer("🦾 Вот несколько отзывов:")
    # Можно добавить отправку фото-отзывов тут

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer("💰 Бот от 20к до 100к+ в зависимости от задач. Простой — заявки, AI, таблица. Премиум — расписание, CRM, интеграции.")

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer("📍 Подходит для: детейлинг, мебель, курсы, врачи, авто, салоны красоты, школы, юристы, продюсеры и др.")

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("✍️ Как тебя зовут?")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🔹 Чем занимаешься?")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🌟 Какая цель у бота?")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой бюджет?")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Телефон или @ник")

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    await msg.answer(f"✅ Спасибо! Заявка принята:\nИмя: {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nБюджет: {data.get('budget')}\nКонтакт: {msg.text}")
    await state.clear()

@router.message()
async def ai_chat(msg: Message):
    try:
        prompt = [
            {"role": "system", "content": "Ты — Telegram-ассистентка Элиан. Вдохновляешь, подсказываешь, помогаешь подобрать тариф под бизнес клиента."},
            {"role": "user", "content": msg.text}
        ]
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.8)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        print("GPT error:", e)
        await msg.answer("⚠️ Упс! Что-то пошло не так. Попробуй ещё раз.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
