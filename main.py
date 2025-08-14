import os, json, asyncio, re, logging
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import gspread, openai, pytz
import dateparser

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    logging.error("❌ Отсутствуют переменные окружения в .env")
    raise ValueError("⚠️ Заполни все переменные: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_data = sheet.worksheet("Общая")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
    booking = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="❓ Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def find_row(sheet, col_index, value):
    data = sheet.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    return ["id", "full_name", "name", "niche", "goal", "traffic", "budget", "contact", "booking_date", "has_applied", "created_at", "updated_at"]

def get_user_record(user_id: int) -> dict:
    try:
        records = sheet_data.get_all_records()
        for row in records:
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}
def update_user_data(user_id: int, data: dict):
    try:
        headers = sheet_data.row_values(1)
        if not headers:
            headers = get_headers()
            sheet_data.insert_row(headers, 1)

        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            while len(row) < len(headers):
                row.append("")
            for k, v in data.items():
                if k in headers:
                    row[headers.index(k)] = v
            row[headers.index("updated_at")] = now_str()
            sheet_data.update(f"A{row_index}", [row])
        else:
            new_row = ["" for _ in headers]
            new_row[headers.index("id")] = str(user_id)
            new_row[headers.index("created_at")] = now_str()
            new_row[headers.index("updated_at")] = now_str()
            for k, v in data.items():
                if k in headers:
                    new_row[headers.index(k)] = v
            sheet_data.append_row(new_row)
    except Exception as e:
        logging.error("update_user_data error: %s", e)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        now = now_str()
        sheet_chat.append_row([now, name, str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_chat_history(user_id: int, limit=20):
    try:
        rows = sheet_chat.get_all_values()[1:]
        user_rows = [r for r in rows if r[2] == str(user_id)]
        history = [{"role": r[3], "content": r[4]} for r in user_rows[-limit*2:] if r[3] in ("user", "assistant")]
        return history
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "💇 @DariaHairProBot — мастер красоты\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.message()
async def free_chat(msg: Message, state: FSMContext):
    try:
        memory = get_user_record(msg.from_user.id)
        name = memory.get("name", msg.from_user.first_name)
        extracted = extract_fields_from_text(msg.text)
        if extracted:
            update_user_data(msg.from_user.id, extracted)
        save_chat_message(msg.from_user.id, name, "user", msg.text)

        history = get_chat_history(msg.from_user.id)
        messages = [{"role": "system", "content": "Ты — Telegram-ассистентка Элиан. Уверенная, тёплая и умная. Помни прошлое, строй диалог по смыслу. Если клиент готов — веди к заявке или предложи записаться."}] + history + [{"role": "user", "content": msg.text}]
        r = openai.chat.completions.create(model="gpt-4", messages=messages, temperature=0.8)
        reply = r.choices[0].message.content.strip()
        save_chat_message(msg.from_user.id, name, "assistant", reply)
        await msg.answer(reply)
    except Exception as e:
        logging.error("free_chat error: %s", e)
        await msg.answer("⚠️ Упс, что-то пошло не так.")
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"📦 Таблица:\n{record}\n\n🧠 Сессия:\n{session}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Я всё забыла. Можем начать сначала!")

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💼 <b>Telegram-боты под ключ</b>\n\n"
        "🔹 <b>LITE — от 15 000 ₽</b>\n"
        "Качественный бот для заявок и презентации.\n\n"
        "🔹 <b>STARTER — от 30 000 ₽</b>\n"
        "AI, память, чат и сбор клиентов.\n\n"
        "🔹 <b>BUSINESS — от 50 000 ₽</b>\n"
        "Запись, расписание, автоответы.\n\n"
        "🔹 <b>PRO — от 75 000 ₽</b>\n"
        "CRM, гибкая логика, статистика.\n\n"
        "🔹 <b>ULTIMATE — от 100 000 ₽</b>\n"
        "Бот-продавец: продаёт, записывает, закрывает.\n\n"
        "📩 Есть другой бюджет или задача? Напиши — подберу решение."
    )
    await call.message.answer(text)
async def main():
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
