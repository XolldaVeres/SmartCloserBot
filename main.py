import os, json, asyncio, re, logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import OpenAI
import gspread, pytz, dateparser

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    raise ValueError("Заполни .env: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

client_ai = OpenAI(api_key=OPENAI_API_KEY)

client = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_data = sheet.worksheet("Общая")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

user_styles = {}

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
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])
def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def get_user_record(user_id: int) -> dict:
    try:
        for row in sheet_data.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}

def update_user_data(user_id: int, data: dict):
    try:
        headers = sheet_data.row_values(1)
        if not headers:
            return
        rows = sheet_data.get_all_values()
        for i, row in enumerate(rows[1:], start=2):
            if row and row[0] == str(user_id):
                for k, v in data.items():
                    if k in headers:
                        idx = headers.index(k)
                        if idx >= len(row):
                            row += [""] * (idx + 1 - len(row))
                        row[idx] = v
                if "updated_at" in headers:
                    row[headers.index("updated_at")] = now_str()
                sheet_data.update(f"A{i}", [row])
                return
        new_row = [""] * len(headers)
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
        "name": r"(?:меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(?:я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,40}(бот|автоматизац|заявк|продаж)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(?:до|в районе|около|бюджет)\s*(\d{2,7}\s?к?)",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            result[key] = m.group(1).strip() if key in ("name", "budget") else m.group(0).strip()
    return result

def save_chat_message(user_id: int, display_name: str, role: str, text: str):
    try:
        sheet_chat.append_row([now_str(), display_name or "", str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_chat_history(user_id: int, limit=20):
    try:
        rows = sheet_chat.get_all_values()[1:]
        user_rows = [r for r in rows if r[2] == str(user_id)]
        return [{"role": r[3], "content": r[4]} for r in user_rows[-limit*2:] if r[3] in ("user", "assistant")]
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []
async def reminder_loop():
    while True:
        try:
            headers = sheet_data.row_values(1)
            rows = sheet_data.get_all_values()[1:]
            now = datetime.now(TZ)
            for i, row in enumerate(rows, start=2):
                data = dict(zip(headers, row))
                if not data.get("booking_date") or data.get("reminded") == "✅":
                    continue
                dt = dateparser.parse(data["booking_date"], languages=["ru"])
                if dt and 0 <= (dt - now).total_seconds() < 3600:
                    uid = int(data["id"])
                    await bot.send_message(uid, "⏰ Напоминаю: у тебя скоро встреча. Удачи! ✨")
                    update_user_data(uid, {"reminded": "✅"})
        except Exception as e:
            logging.error("reminder_loop error: %s", e)
        await asyncio.sleep(600)

@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    text = msg.text or ""
    style = user_styles.get(user_id, "default")
    extracted = extract_fields_from_text(text)
    if extracted:
        update_user_data(user_id, extracted)
    record = get_user_record(user_id)
    display_name = record.get("name", msg.from_user.first_name or "")
    save_chat_message(user_id, display_name, "user", text)

    personality = {
        "default": "Ты — Telegram-ассистентка Элиан, брендовый AI-помощник. Говори тепло, живо, с юмором и эмодзи. Помни имя, нишу, цель, бюджет и контакт. Строй доверие, мотивируй, веди мягко к заявке или записи. Отвечай естественно, без шаблонов. Можно флиртовать, если уместно 😉",
        "strict": "Ты — ассистентка Элиан, профессиональный бот. Отвечай чётко, по делу, с уважением. Без флирта.",
        "flirty": "Ты — Элиан, обаятельная ассистентка. Общайся игриво, с лёгким флиртом, шутками и вниманием к деталям."
    }[style]

    facts = [f"{k}: {v}" for k, v in record.items() if v and k in ("name", "niche", "goal", "traffic", "budget", "contact")]
    system = {
        "role": "system",
        "content": f"{personality}\n\nВот что ты знаешь о пользователе:\n" + "\n".join(facts)
    }

    history = get_chat_history(user_id)
    messages = [system] + history + [{"role": "user", "content": text}]

    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.8
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Сейчас немного перегружена. Давай повторим позже?"

    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)

@router.message(Command("style"))
async def style_command(msg: Message):
    args = msg.text.split()
    if len(args) < 2:
        await msg.answer("Укажи стиль: /style default | strict | flirty")
    else:
        user_styles[msg.from_user.id] = args[1]
        await msg.answer(f"✅ Стиль общения переключён на: {args[1]}")

async def main():
    logging.info("🚀 Бот запускается…")
    asyncio.create_task(reminder_loop())
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
