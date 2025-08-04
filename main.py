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
sheet_memory = sheet.worksheet("Память")
sheet_schedule = sheet.worksheet("Расписание")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку 💪", callback_data="form")],
    [InlineKeyboardButton(text="Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="Отзывы", callback_data="reviews")],
    [InlineKeyboardButton(text="Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="Где применяется", callback_data="cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 4 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=keyboard)

@router.callback_query(F.data == "form")
async def start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("Как тебя зовут? 😊")
    await state.set_state(Form.name)

@router.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Чем занимаешься или в какой нише работаешь? 🧩")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def get_niche(message: Message, state: FSMContext):
    await state.update_data(niche=message.text)
    await message.answer("Какую цель хочешь достичь? 🚀")
    await state.set_state(Form.goal)
@router.message(Form.goal)
async def get_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await message.answer("Откуда идет трафик? (сайт, Instagram и т.п.) 🌐")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def get_traffic(message: Message, state: FSMContext):
    await state.update_data(traffic=message.text)
    await message.answer("Какой у тебя примерный бюджет? 💰")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def get_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    await message.answer("Оставь контакт для связи (телефон, @username или email) 📲")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    data = await state.update_data(contact=message.text)
    data = await state.get_data()

    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    row = [now, data['name'], data['niche'], data['goal'], data['traffic'], data['budget'], data['contact']]
    sheet_app.append_row(row)

    text = (
        f"📥 Новая заявка от {data['name']}:\n"
        f"Ниша: {data['niche']}\n"
        f"Цель: {data['goal']}\n"
        f"Бюджет: {data['budget']}\n"
        f"Трафик: {data['traffic']}\n"
        f"Контакт: {data['contact']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await message.answer("Спасибо! Я записала заявку. Скоро свяжемся ✨")
    await state.clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
