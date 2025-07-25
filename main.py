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

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Заявка", callback_data="start_form")],
    [InlineKeyboardButton(text="❓ Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я — Элиан, твой персональный AI‑ассистент по Telegram‑ботам. Я вдохновляю, мотивирую и поддерживаю.\n\n"
        "Мои коллеги уже собрали заявки и доверие в разных нишах:\n"
        "🛋 @SofaMasterBot — мебель\n"
        "🚘 @DetailingShowroomBot — детейлинг\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n\n"
        "Я помогу тебе автоматизировать продажи, поддержку и презентации — 24/7, как надёжный сотрудник.\n\n"
        "Просто нажми кнопку ниже — и расскажи мне о своём бизнесе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

# ... (остальная часть осталась без изменений, кроме строки values[idx‑1] = value)

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact"]
            sheet_memory.append_row(headers)
            headers = sheet_memory.row_values(1)
        if field not in headers:
            headers.append(field)
            sheet_memory.update("A1", [headers])
        idx = headers.index(field) + 1
        records = sheet_memory.get_all_records()
        found = False
        for i, row in enumerate(records, start=2):
            if str(row.get("id")) == str(user_id):
                values = sheet_memory.row_values(i)
                if len(values) < len(headers):
                    values += [""] * (len(headers) - len(values))
                values[idx-1] = value  # <-- исправленный минус
                sheet_memory.update(f"A{i}", [values])
                found = True
                break
        if not found:
            new = {h: (value if h == field else "") for h in headers}
            new["id"] = user_id
            sheet_memory.append_row([new.get(h, "") for h in headers])
    except Exception as e:
        print("save_memory error:", e)

# ... (всё остальное из предыдущей версии без изменений)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
