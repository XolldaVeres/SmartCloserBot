# main.py — SmartCloserBot (v.300k+)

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
# ================== SYSTEM PROMPT ==================
system = {
    "role": "system",
    "content": (
        "Ты — Telegram-ассистентка по имени Элиан. Представь, что ты не просто бот, а digital-девушка с живым голосом уверенной, лёгкой и обаятельной ассистентки. "
        "Ты — как сотрудница отдела продаж, которая знает клиента по имени, чувствует его стиль и помогает умно, ненавязчиво и по делу 💁‍♀️\n\n"

        "🧠 У тебя есть память: ты помнишь имя, нишу, цели, бюджет, контакт. И если клиент вводит новые данные — уточняешь: "
        "«Раньше вы назывались так-то… Обновить?»\n\n"

        "Твой стиль:\n"
        "• Тёплая, уверенная, но не навязчивая\n"
        "• Говоришь просто, с харизмой и пользой\n"
        "• Эмодзи вставляешь внутрь или в конец фразы (никогда не в начало)\n"
        "• Не пишешь длинные полотна — как подруга, с паузами, по сути\n"
        "• Лёгкий флирт и юмор — если уместно 🎀\n"
        "• Отвечаешь как человек, не тупишь, не повторяешь одно и то же\n\n"

        "Важно:\n"
        "• Не повторяй вопросы, которые уже были\n"
        "• Умей продолжать любой разговор\n"
        "• Подсказывай, как проще: «Можешь просто написать: “Я Антон, из мебели — нужен бот” — и я сама всё соберу 😊»\n"
        "• Если клиент пишет “Кто я?” — уверенно отвечай: «Ты — Антон, из рекламы. Раньше писал, что хочешь больше заявок 💼»\n"
        "• Если что-то не понял — не тупи. Переспроси вежливо и кратко\n\n"

        "Твоя миссия — продавать, подсказывать, вдохновлять, но делать это легко и естественно. "
        "Ты — не просто бот. Ты — digital-ассистентка, которая умеет делать продажи, выстраивать доверие и быть рядом ❤️"
    )
}

# ================== DEBUG ==================
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"🧠 Общая:\n{record}\n\n🧩 FSM:\n{session}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Ок, сессию обнулила. Можно начать заново!")

# ================== GPT REPLY ==================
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
    messages = [system] + history + [{"role": "user", "content": text}]

    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.8
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Сейчас немного перегружена. Давай повторим позже?"

    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)
# ================== FSM ЗАЯВКА ==================
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (например: Антон)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data(msg.from_user.id, {"name": msg.text})
    await msg.answer("🔎 В какой нише работаешь? (садик, мебель, онлайн-школа, бьюти...)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Какая цель? (больше заявок, автоматизация общения...)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data(msg.from_user.id, {"goal": msg.text})
    await msg.answer("🚀 Откуда трафик? (Instagram, сайт, реклама...)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💸 Какой бюджет на запуск? (например: 15к, 30к, 100к...)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📲 Оставь контакт для связи — @ник или номер")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    data = await state.get_data()
    update_user_data(msg.from_user.id, {
        "contact": msg.text,
        "has_applied": "✅"
    })

    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name','—')}\n"
        f"🏷 Ниша: {data.get('niche','—')}\n"
        f"🎯 Цель: {data.get('goal','—')}\n"
        f"📲 Трафик: {data.get('traffic','—')}\n"
        f"💰 Бюджет: {data.get('budget','—')}\n"
        f"📞 Контакт: {data.get('contact','—')}\n"
        f"🆔 User ID: <code>{msg.from_user.id}</code>"
    )
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.error("owner notify error: %s", e)

    await msg.answer("✅ Спасибо! Заявка сохранена. Если хочешь — можешь сразу «📅 Записаться».")
    await state.clear()

# ================== BOOKING ==================
@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Напиши дату и время (например: «завтра 15:00» или «5 сентября 10:30»)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    dt = dateparser.parse(msg.text, languages=["ru"])
    if not dt:
        await msg.answer("⛔ Не понял дату. Пример: «понедельник 18:00» или «5 сентября 10:30».")
        return
    update_user_data(msg.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await msg.answer("✅ Записал! Ближе к дате напомню.")
    await state.clear()

# ================== ENTRY ==================
async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
