import os, json, asyncio, re
from datetime import datetime, timedelta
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
    need = State()
    portfolio = State()
    interests = State()
    contact = State()
    start_ready = State()

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

def is_slot_available(dt: datetime) -> bool:
    records = sheet_schedule.get_all_values()
    for row in records[1:]:
        try:
            booked = datetime.strptime(row[0], "%Y-%m-%d %H:%M").astimezone(TZ)
            if abs((booked - dt).total_seconds()) < 3600:
                return False
        except:
            continue
    return dt > datetime.now(TZ)

def save_schedule(user_id: int, name: str, dt: datetime):
    sheet_schedule.append_row([dt.strftime("%Y-%m-%d %H:%M"), name, str(user_id)])

async def set_reminder(chat_id: int, text: str, dt: datetime):
    delay = (dt - datetime.now(TZ)).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
        await bot.send_message(chat_id, f"⏰ Напоминание: {text}")

def save_memory(user_id: int, field: str, value: str):
    records = sheet_memory.get_all_records()
    headers = sheet_memory.row_values(1)
    if not headers:
        headers = ["id", "name", "niche", "goal", "traffic", "budget", "need", "portfolio", "interests", "contact", "start_ready"]
        sheet_memory.append_row(headers)
    if field not in headers:
        headers.append(field)
        sheet_memory.update("A1", [headers])

    field_index = headers.index(field) + 1
    for idx, row in enumerate(records, start=2):
        if str(row.get("id")) == str(user_id):
            sheet_memory.update_cell(idx, field_index, value)
            return

    new_row = {h: "" for h in headers}
    new_row["id"] = user_id
    new_row[field] = value
    values = [new_row.get(h, "") for h in headers]
    sheet_memory.append_row(values)

def get_memory(user_id: int):
    for row in sheet_memory.get_all_records():
        if str(row.get("id")) == str(user_id):
            return row
    return {}

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    text = (
        "👋 Привет!\n"
        "Я Элиан — Telegram-ассистентка, которая умеет продавать и удивлять 😌\n"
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
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="start_form")]
    ])
    photo = FSInputFile("images/photo2.jpg")
    await msg.answer_photo(photo, caption=text, reply_markup=buttons)

@router.callback_query(F.data == "start_form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@router.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "id", msg.from_user.id)
    save_memory(msg.from_user.id, "name", msg.text)
    save_chat_message(msg.from_user.id, msg.text, msg.text)
    await state.update_data(name=msg.text)
    await msg.answer("Сфера или ниша? (например: студия, СТО, клиника)")
    await state.set_state(Form.niche)

# остальные шаги формы не меняем, они работают корректно, при желании можно вставить save_chat_message в каждый шаг для логов

@router.message()
async def free_chat(msg: Message):
    name = get_memory(msg.from_user.id).get("name", "—")
    save_chat_message(msg.from_user.id, name, msg.text)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
