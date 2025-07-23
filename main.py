import os, json, asyncio, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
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
TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    budget = State()
    contact = State()
    start_ready = State()

async def set_reminder(chat_id: int, text: str, dt: datetime):
    delay = (dt - datetime.now(TZ)).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
        await bot.send_message(chat_id, f"⏰ Напоминание: {text}")

def save_memory(user_id: int, field: str, value: str):
    # Надёжная загрузка структуры
    try:
        headers = sheet_memory.row_values(1)
    except:
        headers = []
    if not headers:
        headers = ["id","name","niche","goal","budget","contact","start_ready"]
        sheet_memory.append_row(headers)
    if field not in headers:
        headers.append(field)
        sheet_memory.update("A1", [headers])
    # Обновление или добавление
    records = sheet_memory.get_all_records()
    for idx, row in enumerate(records, start=2):
        if str(row.get("id")) == str(user_id):
            col = headers.index(field) + 1
            sheet_memory.update_cell(idx, col, value)
            return
    new_row = ["" for _ in headers]
    new_row[headers.index("id")] = str(user_id)
    new_row[headers.index(field)] = value
    sheet_memory.append_row(new_row)

def get_memory(user_id: int):
    for row in sheet_memory.get_all_records():
        if str(row.get("id")) == str(user_id):
            return row
    return {}

start_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📌 Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "👋 Привет!\n"
        "Я <b>Элиан</b> — Telegram-ассистентка, которая умеет продавать и удивлять 😌\n"
        "Хочешь такого же бота, который работает 24/7 и приносит заявки каждый день?\n\n"
        "Вот 3 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo=photo, caption=caption, reply_markup=start_keyboard)

@router.callback_query(F.data == "start_form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Как вас зовут? 😊")
    await state.set_state(Form.name)

@router.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "id", str(msg.from_user.id))
    save_memory(msg.from_user.id, "name", msg.text)
    await state.update_data(name=msg.text)
    await msg.answer("Чем занимаетесь? Какая у вас ниша? ✨")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def step_niche(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.update_data(niche=msg.text)
    await msg.answer("Что хотите от бота? Например: заявки, расписание, продажи? 💼")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def step_goal(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.update_data(goal=msg.text)
    await msg.answer("Какой у вас бюджет на запуск? 💸")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def step_budget(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.update_data(budget=msg.text)
    await msg.answer("Оставьте телеграм или телефон для связи 📞")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def step_contact(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "contact", msg.text)
    await state.update_data(contact=msg.text)
    await msg.answer("Когда планируете стартовать? На днях или позже? 🗓")
    await state.set_state(Form.start_ready)

@router.message(Form.start_ready)
async def step_start_ready(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "start_ready", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ)
    sheet_app.append_row([
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("budget"), data.get("contact"), data.get("start_ready"),
        now.strftime("%Y-%m-%d %H:%M")
    ])
    await bot.send_message(OWNER_ID, f"🌸 Новая заявка от {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nБюджет: {data.get('budget')}\nКонтакт: {data.get('contact')}")
    await msg.answer("✨ Спасибо! Всё получила. Если что — я тут, можем ещё поболтать 💬")
    asyncio.create_task(set_reminder(msg.chat.id, "связь по заявке", now + timedelta(hours=3)))
    await state.clear()

@router.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer("Здесь будут часто задаваемые вопросы.")

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    await callback.answer()
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1,7)]
    media = [InputMediaPhoto(media=ph) for ph in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@router.callback_query(F.data == "services")
async def services_handler(callback):
    await callback.answer()
    await callback.message.answer("💼 Услуги и цены: ...")

@router.callback_query(F.data == "use_cases")
async def use_cases_handler(callback):
    await callback.answer()
    await callback.message.answer("📍 Где применяется: ...")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
