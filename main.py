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
from os import listdir
from os.path import isfile, join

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

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])

def save_memory(user_id: int, field: str, value: str):
    headers = sheet_memory.row_values(1)
    if field not in headers:
        headers.append(field)
        sheet_memory.update("A1", [headers])
    field_index = headers.index(field) + 1
    records = sheet_memory.get_all_records()
    for idx, row in enumerate(records, start=2):
        if str(row.get("id")) == str(user_id):
            sheet_memory.update_cell(idx, field_index, value)
            return
    new_row = {h: "" for h in headers}
    new_row["id"] = user_id
    new_row[field] = value
    values = [new_row.get(h, "") for h in headers]
    sheet_memory.append_row(values)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    if re.search(r"\b(меня зовут|я)\b", text, re.IGNORECASE):
        match = re.search(r"\b(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]{2,})", text, re.IGNORECASE)
        if match:
            result["name"] = match.group(2).strip()
    match = re.search(r"\b(до|в районе|около|бюджет)\s*(\d{2,6})", text, re.IGNORECASE)
    if match:
        result["budget"] = match.group(2).strip()
    contact_match = re.search(r"@\w{4,}|\+7\d{10}|\d{10}|[\w\.-]+@[\w\.-]+", text)
    if contact_match:
        result["contact"] = contact_match.group(0)
    return result

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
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
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где мои клоны уже применяются:\n\n"
        "• студии мебели и диванов 🛋\n"
        "• СТО и авто-детейлинг 🚗\n"
        "• стоматологии и клиники 🦷\n"
        "• репетиторы и коучи 📚\n"
        "• салоны красоты и бровисты 💅\n"
        "• психологи, астрологи 🔮\n"
        "• детские сады и школы 👶\n"
        "• фотографы и видеографы 📸\n"
        "• клининг и ремонт 🧼🔧\n"
        "• онлайн-курсы и марафоны 🎓\n"
        "• турагентства и эвенты ✈️\n"
        "• и ещё 50+ направлений 🎯"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    files = sorted([f for f in listdir("images/reviews") if isfile(join("images/reviews", f))])
    album = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{name}")) for name in files]
    if album:
        await callback.message.answer("🧾 Вот реальные отзывы клиентов:")
        await callback.message.answer_media_group(media=album)
    else:
        await callback.message.answer("Папка с отзывами пуста. Добавь картинки в images/reviews/")
    await callback.answer()

# Продолжение на следующем фрагменте…
