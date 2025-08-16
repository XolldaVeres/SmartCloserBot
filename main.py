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
import gspread, pytz, dateparser

# OpenAI >=1.x
from openai import OpenAI

# ── ENV ────────────────────────────────────────────────────────────────────────
load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    raise ValueError("Заполни .env: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON")

# ── CORE ───────────────────────────────────────────────────────────────────────
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

client = OpenAI(api_key=OPENAI_API_KEY)

gc = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
spread = gc.open_by_url(GOOGLE_SHEET_URL)
sheet_data = spread.worksheet("Общая")
sheet_chat = spread.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# ── FSM ────────────────────────────────────────────────────────────────────────
class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
    booking = State()

# ── UI ─────────────────────────────────────────────────────────────────────────
main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
])

# ── HELPERS (time, headers, find, io) ─────────────────────────────────────────
def now_str() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def get_headers():
    # оставляем full_name для совместимости со старыми таблицами (не используем активно)
    return ["id","full_name","name","niche","goal","traffic","budget","contact","booking_date","has_applied","created_at","updated_at"]

def find_row(ws, col_index, value):
    try:
        col = ws.col_values(col_index)
        for i, v in enumerate(col, start=1):
            if str(v) == str(value):
                return i
    except Exception as e:
        logging.error("find_row error: %s", e)
    return None

def ensure_headers():
    headers = sheet_data.row_values(1)
    if not headers:
        sheet_data.insert_row(get_headers(), 1)
    return sheet_data.row_values(1)

def get_user_record(user_id: int) -> dict:
    try:
        for row in sheet_data.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}

def _write_row(row_index: int, row_values: list):
    # избегаем DeprecationWarning у gspread
    sheet_data.update(range_name=f"A{row_index}", values=[row_values])

def update_user_data_force(user_id: int, data: dict):
    """Жёстко перезаписывает переданные поля (используем для имени, если клиент сам представился)."""
    try:
        headers = ensure_headers()
        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            while len(row) < len(headers): row.append("")
            for k, v in data.items():
                if k in headers:
                    row[headers.index(k)] = v
            row[headers.index("updated_at")] = now_str()
            _write_row(row_index, row)
        else:
            # создаём новую строку и заполняем известным
            new_row = [""] * len(headers)
            new_row[headers.index("id")] = str(user_id)
            new_row[headers.index("created_at")] = now_str()
            new_row[headers.index("updated_at")] = now_str()
            for k, v in data.items():
                if k in headers: new_row[headers.index(k)] = v
            sheet_data.append_row(new_row)
    except Exception as e:
        logging.error("update_user_data_force error: %s", e)

def update_user_data_fill_empty(user_id: int, data: dict):
    """Заполняет только пустые поля (мягкий синхрон из чата)."""
    try:
        headers = ensure_headers()
        row_index = find_row(sheet_data, 1, user_id)
        if not row_index:
            # если записи нет — создаём с тем, что пришло
            new_row = [""] * len(headers)
            new_row[headers.index("id")] = str(user_id)
            new_row[headers.index("created_at")] = now_str()
            for k, v in data.items():
                if k in headers: new_row[headers.index(k)] = v
            new_row[headers.index("updated_at")] = now_str()
            sheet_data.append_row(new_row)
            return
        row = sheet_data.row_values(row_index)
        while len(row) < len(headers): row.append("")
        changed = False
        for k, v in data.items():
            if k in headers:
                idx = headers.index(k)
                if not str(row[idx]).strip() and str(v).strip():
                    row[idx] = v
                    changed = True
        if changed:
            row[headers.index("updated_at")] = now_str()
            _write_row(row_index, row)
    except Exception as e:
        logging.error("update_user_data_fill_empty error: %s", e)

def update_user_data(user_id: int, data: dict):
    """Обычное обновление (используем в анкете и записи)."""
    try:
        headers = ensure_headers()
        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            while len(row) < len(headers): row.append("")
            for k, v in data.items():
                if k in headers: row[headers.index(k)] = v
            row[headers.index("updated_at")] = now_str()
            _write_row(row_index, row)
        else:
            new_row = [""] * len(headers)
            new_row[headers.index("id")] = str(user_id)
            new_row[headers.index("created_at")] = now_str()
            new_row[headers.index("updated_at")] = now_str()
            for k, v in data.items():
                if k in headers: new_row[headers.index(k)] = v
            sheet_data.append_row(new_row)
    except Exception as e:
        logging.error("update_user_data error: %s", e)

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        sheet_chat.append_row([now_str(), name or "", str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_chat_history(user_id: int, limit=20):
    try:
        rows = sheet_chat.get_all_values()[1:]
        rows = [r for r in rows if r[2] == str(user_id) and r[3] in ("user", "assistant")]
        return [{"role": r[3], "content": r[4]} for r in rows[-limit*2:]]
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []

def extract_fields_from_text(text: str) -> dict:
    """Лёгкий парсинг фактов из свободного текста."""
    result = {}
    if not text: return result
    patterns = {
        "name": r"(?:меня зовут|зови меня|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(?:я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(?:хочу|нужен|ищу).{0,40}(бот|автоматизац|заявк)",
        "traffic": r"(instagram|инста|сайт|seo|таргет|реклама|холодн|трафик)",
        "budget": r"(?:до|в районе|около|бюджет)\s*([0-9]{2,7}\s?[кk]?)",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
    }
    for key, pattern in patterns.items():
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            result[key] = (m.group(1) if key in ("name","budget") else m.group(0)).strip()
    return result
# ── PRESENTATION, SERVICES, USE-CASES, FEEDBACK ───────────────────────────────
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo_path = "images/photo3.jpg"
    if not os.path.exists(photo_path):
        photo_path = "images/photo2.jpg" if os.path.exists("images/photo2.jpg") else None

    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7.\n\n"
        "Вот 5 живых примеров, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n"
        "💇 @DariaHairProBot — бьюти-мастер и онлайн-запись\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n• отвечают на вопросы\n• продают услуги\n• напоминают клиенту\n\n"
        "Хочешь такого же? Нажми кнопку ниже и расскажи о себе ✍️"
    )
    if photo_path:
        await msg.answer_photo(FSInputFile(photo_path), caption=caption, reply_markup=main_keyboard)
    else:
        await msg.answer(caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    media = []
    for i in range(1, 7):
        p = f"images/reviews/rev{i}.jpg"
        if os.path.exists(p):
            media.append(InputMediaPhoto(media=FSInputFile(p)))
    if media:
        await call.message.answer_media_group(media)
        await call.message.answer("📸 Реальные кейсы и отзывы. Готов запустить своего ассистента? Нажми «✍️ Оставить заявку».")
    else:
        await call.message.answer("⚠️ Не нашёл файлы отзывов images/reviews/rev1..rev6.jpg")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    text = (
        "📍 <b>Где применяются боты и почему важно не тянуть?</b>\n\n"
        "🏥 Клиники • 💇 Салоны • ✍️ Репетиторы • 🚘 Автосервисы • 🛋 Студии мебели • 🧰 Ремонт • 🏠 Недвижимость • 📦 Маркетплейсы\n"
        "🎓 Онлайн-школы • 🧘 Фитнес/йога • 🎤 Ивенты • ✒️ Тату/ПМ • 💼 Консалтинг • 📣 Реклама • ⚖️ Юристы • 🐾 Ветклиники\n"
        "☕ Кофейни • 🛠 СТО/шиномонтаж • 🧴 Косметологи и др.\n\n"
        "⚡ Факты: студия мебели — 34 заявки за 2 недели; бьюти-мастер — расписание на месяц; автосервис — минус 70% рутины.\n"
        "⏳ Пока ты думаешь — конкуренты уже автоматизируют заявки. Жми «✍️ Оставить заявку» — запустим твоего ассистента."
    )
    await call.message.answer(text)

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💰 <b>Тарифы и что входит</b>\n\n"
        "🔸 <b>LITE — от 15 000 ₽</b>\n"
        "• Заявки • Память • Отзывы • «Где применяется» • Таблицы Google\n\n"
        "🔹 <b>STARTER — от 30 000 ₽</b>\n"
        "• Всё из LITE + AI-диалог + извлечение фактов из чата + ответ «Кто я?» из таблицы\n\n"
        "🔶 <b>BUSINESS — от 50 000 ₽</b>\n"
        "• Онлайн-запись + лимиты/подтверждения + базовые напоминания\n\n"
        "🟣 <b>PRO — от 75 000 ₽</b>\n"
        "• Интеграции (CRM/оплаты), мини-админка, сегменты, A/B-скрипты\n\n"
        "🏆 <b>ULTIMATE — от 100 000 ₽</b>\n"
        "• Бот-продавец: автоворонки, рассылки, лид-магниты, полная адаптация\n\n"
        "💬 Другой бюджет? Напиши — подстроимся под задачу."
    )
    await call.message.answer(text)

# ── WHO AM I (строго из таблицы «Общая») ───────────────────────────────────────
def format_profile(rec: dict) -> str:
    return (
        "🧾 <b>Твоя карточка</b>\n"
        f"👤 Имя: {rec.get('name','—')}\n"
        f"🏷 Ниша: {rec.get('niche','—')}\n"
        f"🎯 Цель: {rec.get('goal','—')}\n"
        f"📲 Трафик: {rec.get('traffic','—')}\n"
        f"💰 Бюджет: {rec.get('budget','—')}\n"
        f"📞 Контакт: {rec.get('contact','—')}\n"
        f"📅 Запись: {rec.get('booking_date','—')}"
    )

@router.message(F.text.regexp(r"^\s*(кто я\??|что ты про меня знаешь\??)\s*$", flags=re.IGNORECASE))
async def who_am_i(msg: Message):
    rec = get_user_record(msg.from_user.id)
    if not rec or not rec.get("name"):
        await msg.answer("Чтобы отвечать точно, назови, как к тебе обращаться: «меня зовут Антон».")
        return
    await msg.answer(format_profile(rec))

# ── FORM (анкета) ─────────────────────────────────────────────────────────────
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (именно так буду обращаться)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data_force(msg.from_user.id, {"name": msg.text})
    await msg.answer("🔎 Какая у тебя ниша?")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Какая цель у тебя?")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data(msg.from_user.id, {"goal": msg.text})
    await msg.answer("🚀 Откуда трафик?")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💸 Какой бюджет?")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📲 Контакт (номер, ник или почта)?")
    await state.set_state(Form.contact)

def owner_text(uid: int, data: dict) -> str:
    return (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name','—')}\n"
        f"🏷 Ниша: {data.get('niche','—')}\n"
        f"🎯 Цель: {data.get('goal','—')}\n"
        f"📲 Трафик: {data.get('traffic','—')}\n"
        f"💰 Бюджет: {data.get('budget','—')}\n"
        f"📞 Контакт: {data.get('contact','—')}\n"
        f"🆔 User ID: <code>{uid}</code>"
    )

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    data = await state.get_data()
    update_user_data(msg.from_user.id, {"contact": msg.text, "has_applied": "✅"})
    # уведомление владельцу
    try:
        await bot.send_message(OWNER_ID, owner_text(msg.from_user.id, data))
    except Exception as e:
        logging.error("send owner notify error: %s", e)
    await msg.answer("✅ Спасибо! Заявка сохранена. Если хочешь — можешь сразу «📅 Записаться».")
    await state.clear()

# ── BOOKING ───────────────────────────────────────────────────────────────────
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
# ── FREE CHAT (AI + мягкий синхрон фактов) ────────────────────────────────────
@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    text = msg.text or ""

    # лог чата
    mem = get_user_record(user_id)
    name_for_log = mem.get("name", "")
    save_chat_message(user_id, name_for_log, "user", text)

    # извлечённые факты → имя перезаписываем жёстко, остальное — только в пустые поля
    extracted = extract_fields_from_text(text)
    if extracted:
        if "name" in extracted and extracted["name"]:
            update_user_data_force(user_id, {"name": extracted["name"]})
            name_for_log = extracted["name"]
            extracted.pop("name", None)
        if extracted:
            update_user_data_fill_empty(user_id, extracted)

    # диалог для ИИ
    history = get_chat_history(user_id)
    system_prompt = {
        "role": "system",
        "content": (
            "Ты — Telegram-ассистентка Элиан. Отвечай тепло, уверенно и коротко по делу. "
            "Если человек готов — предложи «✍️ Оставить заявку» или «📅 Записаться». "
            "Не выдумывай факты о клиенте — опирайся только на его слова."
        )
    }
    messages = [system_prompt] + history + [{"role": "user", "content": text}]

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
        )
        reply = resp.choices[0].message.content.strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Я на секунду задумалась. Давай повторим сообщение?"

    save_chat_message(user_id, name_for_log, "assistant", reply)
    await msg.answer(reply)

# ── DEBUG & RESET ─────────────────────────────────────────────────────────────
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    rec = get_user_record(msg.from_user.id)
    sess = await state.get_data()
    await msg.answer(f"🧠 Общая:\n{rec}\n\n🧩 FSM:\n{sess}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Ок, сессию обнулила. Можно начать заново!")

# ── RUN ───────────────────────────────────────────────────────────────────────
async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
