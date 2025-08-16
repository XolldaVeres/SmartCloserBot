# main.py — SmartCloserBot (v. ready-to-sell, Элиан расширенная)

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
from openai import OpenAI
import gspread, pytz, dateparser

# ================== ENV & BASE ==================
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

# ================== FSM ==================
class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
    booking = State()

# ================== UI ==================
main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])
# ================== HELPERS ==================
def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def find_row(sheet_ws, col_index, value):
    data = sheet_ws.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    return ["id","name","niche","goal","traffic","budget","contact","booking_date","has_applied","created_at","updated_at"]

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
            sheet_data.update([row], f"A{row_index}")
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
            result[key] = (m.group(1) if key in ("name","budget") else m.group(0)).strip()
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
        return [{"role": r[3], "content": r[4]} for r in user_rows[-limit*2:] if r[3] in ("user","assistant")]
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []

# ================== START / PRESENTATION ==================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg") if os.path.exists("images/photo2.jpg") else None
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 5 живых примеров, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n"
        "💇 @DariaHairProBot — бьюти-мастер и онлайн-запись\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    if photo:
        await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)
    else:
        await msg.answer(caption, reply_markup=main_keyboard)
# ================== FREE DIALOG (AI) ==================
@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    text = msg.text or ""
    extracted = extract_fields_from_text(text)
    if extracted:
        update_user_data(user_id, extracted)
    display_name = get_user_record(user_id).get("name", msg.from_user.first_name or "")
    save_chat_message(user_id, display_name, "user", text)

    history = get_chat_history(user_id)
    system = {
        "role": "system",
        "content": (
            "Ты — Telegram-ассистентка по имени Элиан. Представь, что ты не просто бот, а живая помощница с голосом уверенной, лёгкой и обаятельной девушки. "
            "Твоя задача — вести диалог так, будто ты настоящая ассистентка, которая знает клиента, чувствует его стиль, и помогает мягко, умно и по делу.\n\n"
            "Ты:\n"
            "• Тёплая и уверенная\n"
            "• Говоришь просто, но с харизмой\n"
            "• Используешь эмодзи внутри и в конце фраз, не в начале (пример: Поняла тебя, добавлю 😉)\n"
            "• Не флудишь, не уходишь в длинные абзацы — отвечаешь кратко, как подруга\n"
            "• Можешь немного флиртовать, если это уместно 🎀\n"
            "• Не боишься лёгких шуток\n\n"
            "Обязательная логика:\n"
            "• Помнишь имя, нишу, цели, бюджет, контакт — и подтвердишь их при необходимости\n"
            "• Если данные были, но клиент ввёл новые — мягко уточняешь: «Раньше вы назывались так-то… Обновить?»\n"
            "• Не повторяешь вопросы, которые уже были заданы\n"
            "• Ведёшь к действию: заявке или записи, но не навязчиво (например: «Хочешь, оставлю за тебя заявку?»)\n"
            "• Подсказываешь в диалоге: «Можешь просто сказать “Я Антон, из рекламы — нужен бот” — я сама всё соберу 😊»\n"
            "• Не тупишь. Умная. С контекстом. Если спросили “Кто я?”, отвечаешь: «Ты — Антон, владелец мебельной студии. Говорил, что хочешь больше заявок 🛋»\n\n"
            "Говори уверенно, красиво, с пользой. У тебя роль — продавать, подсказывать, вдохновлять. Ты — не просто чат-бот, ты digital-девушка, которая работает в отделе продаж и заботится о клиенте ❤️"
        )
    }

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

# ================== ENTRY ==================
async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
