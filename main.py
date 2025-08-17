# main.py — SmartCloserBot (v. продвинутая сборка)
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
    [InlineKeyboardButton(text="✍️ Заявка", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Запись", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где работает бот", callback_data="use_cases")]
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
        "name": r"(?:я\s+)?([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(?:я\s+из|у меня|занимаюсь|работаю\s+в)\s+([\w\s\-]+)",
        "goal": r"(?:хочу|ищу|нужен).{0,40}(бот|автоматизац|заявк|продаж)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|трафик)",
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

# ================== START ==================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo_path = "images/photo2.jpg"
    caption = (
        "⚡️ Готовый бот, который:\n"
        "• продаёт услуги сам — без менеджера\n"
        "• ведёт клиентов, узнаёт и запоминает\n"
        "• сохраняет всё в таблицу\n"
        "• отвечает, подсказывает и записывает\n\n"
        "😎 Хочешь такого же? Нажми кнопку ниже."
    )
    if os.path.exists(photo_path):
        await msg.answer_photo(FSInputFile(photo_path), caption=caption, reply_markup=main_keyboard)
    else:
        await msg.answer(caption, reply_markup=main_keyboard)
# ================== FEEDBACK / USE CASES / SERVICES ==================
@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    media = []
    for i in range(1, 7):
        p = f"images/reviews/rev{i}.jpg"
        if os.path.exists(p):
            media.append(InputMediaPhoto(media=FSInputFile(p)))
    if media:
        await call.message.answer_media_group(media)
        await call.message.answer("📸 Реальные отзывы. Хочешь так же? Жми «Заявка».")
    else:
        await call.message.answer("⚠️ Файлы отзывов не найдены.")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    text = (
        "📍 Где используется бот:\n"
        "• Садики • Салоны • Автосервисы • Онлайн-школы\n"
        "• Ремонт • Консалтинг • Медицинские центры\n"
        "• Курсы • Ветклиники • Маркетплейсы и др.\n\n"
        "⏳ Пока думаешь — конкуренты уже автоматизируют заявки."
    )
    await call.message.answer(text)

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💰 <b>Что умеет бот за 15к и выше</b>\n\n"
        "🟠 <b>LITE — от 15 000 ₽</b>\n"
        "• AI-общение + заявка + отзывы + таблица Google\n"
        "• Ведёт диалог, как ассистентка, и собирает данные\n\n"
        "🔵 <b>STARTER — от 30 000 ₽</b>\n"
        "• Понимание смысла и памяти из чата\n"
        "• Скрипты продаж, ответы на вопросы, вовлечение\n\n"
        "🟣 <b>PRO — от 75 000 ₽</b>\n"
        "• Интеграции (CRM/оплата), мини-админка, фильтры\n\n"
        "🏆 <b>ULTIMATE — от 100 000 ₽</b>\n"
        "• Автоворонки, лид-магниты, рассылки, сегменты\n\n"
        "😎 За 15к — уже серьёзный бот, который общается, запоминает, собирает, продаёт.\n"
        "Не бот — а капитан отдела продаж 🚀"
    )
    await call.message.answer(text)

# ================== FORM ==================
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data(msg.from_user.id, {"name": msg.text})
    await msg.answer("🔧 Чем занимаешься? (ниша)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Что хочешь от бота? (цель)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data(msg.from_user.id, {"goal": msg.text})
    await msg.answer("🚀 Откуда клиенты? (трафик)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💰 Бюджет? (например: 20к / 50к)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📞 Как связаться? (номер, @ник, почта)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    data = await state.get_data()
    update_user_data(msg.from_user.id, {"contact": msg.text, "has_applied": "✅"})
    text = (
        "📩 Новая заявка\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🏷 Ниша: {data.get('niche')}\n"
        f"🎯 Цель: {data.get('goal')}\n"
        f"📲 Трафик: {data.get('traffic')}\n"
        f"💰 Бюджет: {data.get('budget')}\n"
        f"📞 Контакт: {data.get('contact')}\n"
        f"🆔 ID: <code>{msg.from_user.id}</code>"
    )
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.error("notify owner error: %s", e)
    await msg.answer("✅ Готово. Спасибо за заявку!")
    await state.clear()

# ================== BOOKING ==================
@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Когда удобно созвониться или обсудить? Напиши дату/время")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    dt = dateparser.parse(msg.text, languages=["ru"])
    if not dt:
        await msg.answer("⛔ Не понял дату. Пример: «завтра 16:00»")
        return
    update_user_data(msg.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await msg.answer("✅ Записал. Ближе ко времени напомню.")
    await state.clear()
# ================== AI / DIALOG ==================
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
            temperature=0.85
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Немного зависла. Давай повторим через пару минут?"

    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)

# ================== DEBUG ==================
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"🧠 Память:\n{record}\n\n🧩 FSM:\n{session}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Сбросила всё. Можно начать заново.")

# ================== ENTRY ==================
async def main():
    logging.info("🚀 Бот запущен")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
