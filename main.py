# main.py — SmartCloserBot (v. branded, memory, flirty, smart)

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

def find_row(sheet_ws, col_index, value):
    data = sheet_ws.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    return ["id","name","niche","goal","traffic","budget","contact","booking_date","has_applied","created_at","updated_at","reminded"]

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
        "niche": r"(?:я из|у меня|занимаюсь|мы —)\s+([\w\s\\-]+)",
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
@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💼 <b>Тарифы ассистентки Элиан:</b>\n\n"
        "🔹 <b>LITE — от 15 000 ₽</b>\n"
        "Идеален для простого старта: бот собирает заявки, отвечает, запоминает имя, показывает отзывы, работает без выходных 🤖\n"
        "Реально помогает в заявках. Работает — как сотрудник.\n\n"
        "🔸 <b>STARTER — от 30 000 ₽</b>\n"
        "Всё то же, плюс мощный AI-диалог, умный разбор текста, кастом скриптов\n"
        "Бот уже говорит как живой 😌\n\n"
        "🔶 <b>BUSINESS — от 50 000 ₽</b>\n"
        "Добавим напоминания, онлайн-запись, фильтры, мини-сегменты\n"
        "Полезно, если клиентов >10 в день\n\n"
        "🟣 <b>PRO — от 75 000 ₽</b>\n"
        "Интеграции, CRM, A/B-воронки, триггеры, админ-панель\n"
        "Уровень: под ключ для бизнеса.\n\n"
        "✨ Все боты создаются с любовью, адаптируются под нишу\n"
        "Не бойся — просто напиши, а я подскажу 💌"
    )
    await call.message.answer(text)

@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    media = []
    for i in range(1, 7):
        p = f"images/reviews/rev{i}.jpg"
        if os.path.exists(p):
            media.append(InputMediaPhoto(media=FSInputFile(p)))
    if media:
        await call.message.answer_media_group(media)
        await call.message.answer("📸 Это реальные отзывы клиентов. Хочешь так же — нажми «✍️ Оставить заявку».")
    else:
        await call.message.answer("⚠️ Отзывы не найдены. Загрузите в images/reviews/.")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    await call.message.answer(
        "📍 Боты работают для салонов, студий, школ, услуг и онлайн-записей. Там, где есть заявки — я могу помочь 💡"
    )

@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (например: Антон)")
    await state.set_state(Form.name)
@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data(msg.from_user.id, {"name": msg.text})
    await msg.answer("🔎 В какой нише работаешь? (садик, мебель, онлайн-школа, бьюти, автосервис...)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Какая цель? (больше заявок, онлайн-запись, автоматизация общения...)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data(msg.from_user.id, {"goal": msg.text})
    await msg.answer("🚀 Откуда трафик? (сайт, Instagram, реклама, рекомендации...)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💸 Какой ориентировочный бюджет? (например: 20к / 50к / 100к)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📲 Контакт для связи — телефон, @ник или почта")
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
    if OWNER_ID:
        try:
            await bot.send_message(OWNER_ID, text)
        except Exception as e:
            logging.error("owner notify error: %s", e)
    await msg.answer("✅ Спасибо! Заявка сохранена. Хочешь — сразу 📅 запишемся?")
    await state.clear()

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
            "Ты — Telegram-ассистентка Элиан: мягкая, умная, иногда шутливая и с лёгкой искрой ✨\n"
            "Общайся тепло, дружелюбно, не клишированно, реагируй на смысл, а не только ключевые слова.\n"
            "Если знаешь имя, нишу, цель, бюджет — используй. Предлагай: «запишемся?» или «хочешь — покажу кейсы».\n"
            "Можешь флиртовать в контексте, но не навязчиво. Ты не просто бот — ты брендовая ассистентка, продающая изнутри ❤️"
        )
    }
    messages = [system] + history + [{"role": "user", "content": text}]
    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.85
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "🙈 Кажется, я немного зависла. Повтори, пожалуйста?"
    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)

async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
