# [ЧАСТЬ 1/4] main.py — SmartCloserBot (v. ready-to-sell, pro, sync+context+tone)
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
from dateparser.search import search_dates

# ========== ENV & BASE ==========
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

# ========== FSM ==========
class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
    booking = State()

# ========== UI ==========
main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])
# [ЧАСТЬ 2/4] HELPERS, ПАМЯТЬ, СИНХРОНИЗАЦИЯ ДАННЫХ (Общая ↔ Чат), ПАРСИНГ ДАТ
def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def find_row(sheet_ws, col_index, value):
    data = sheet_ws.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    # расширили под гибкий профиль
    return [
        "id","name","niche","goal","traffic","budget","contact",
        "booking_date","has_applied","created_at","updated_at",
        "pending_changes","extras","hobby"
    ]

def _ensure_headers():
    headers = sheet_data.row_values(1)
    base = get_headers()
    if not headers:
        sheet_data.insert_row(base, 1)
        return base
    missing = [h for h in base if h not in headers]
    if missing:
        headers = headers + missing
        sheet_data.update([headers], "A1")
    return headers

def get_user_record(user_id: int) -> dict:
    try:
        headers = _ensure_headers()
        for row in sheet_data.get_all_values()[1:]:
            if len(row) == 0:
                continue
            rid = row[0] if len(row) > 0 else ""
            if str(rid) == str(user_id):
                row += [""] * (len(headers) - len(row))
                rec = dict(zip(headers, row))
                # нормализуем JSON-поля
                for fld in ("pending_changes","extras"):
                    if rec.get(fld):
                        try:
                            rec[fld] = json.loads(rec[fld])
                        except Exception:
                            rec[fld] = {}
                    else:
                        rec[fld] = {}
                return rec
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}

def update_user_data(user_id: int, data: dict):
    try:
        headers = _ensure_headers()
        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            row += [""] * (len(headers) - len(row))
            for k, v in data.items():
                if k in ("pending_changes","extras") and isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False)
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
                if k in ("pending_changes","extras") and isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False)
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
        "goal": r"(хочу|нужен|ищу).{0,60}(бот|автоматизац|заявк|продаж|лид)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|рекламы|холодн|трафик|seo|контекст)",
        "budget": r"(?:до|в районе|около|бюджет|~|≈)\s*([\d\s]{2,7}\s?к?)",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
        "hobby": r"(?:хобби|люблю|интересуюсь)\s*[:\-]?\s*([^\n,.]+)"
    }
    for key, pattern in patterns.items():
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            result[key] = (m.group(1) if key in ("name","budget","hobby") else m.group(0)).strip()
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

# --- проверка, присутствует ли компонент времени в исходной фразе
def has_time_component(raw: str) -> bool:
    t = (raw or "").lower()
    # hh:mm или hh.mm
    if re.search(r"\b(\d{1,2})[:.](\d{2})\b", t):
        return True
    # «в 10» / «к 9» / «на 18»
    if re.search(r"\b(в|к|на)\s*\d{1,2}\b", t):
        return True
    # словесное «полдень», «полночь», «утро», «вечер» — считаем как отсутствие точного времени
    return False

# --- Улучшенный парсинг даты/времени: понимает «15го», «завтра 15:00», «15.09 10», «15 сентября 2025 10:30»
def parse_user_datetime(raw: str):
    try:
        text = (raw or "").strip().lower()
        text = re.sub(r"(\d{1,2})\s*го\b", r"\1", text, flags=re.IGNORECASE)
        settings = {
            "PREFER_DATES_FROM": "future",
            "DATE_ORDER": "DMY",
            "RELATIVE_BASE": datetime.now(TZ),
        }
        dt = dateparser.parse(text, languages=["ru","en"], settings=settings)
        if not dt:
            found = search_dates(text, languages=["ru","en"], settings=settings)
            if found and len(found):
                dt = found[0][1]
        return dt, has_time_component(raw)
    except Exception as e:
        logging.error("parse_user_datetime error: %s", e)
        return None, False

# --- Синхронизация фактов: выявляем конфликты и/или дополняем профиль
PROFILE_KEYS = ["name","niche","goal","traffic","budget","contact","booking_date","hobby"]

def compute_conflicts(existing: dict, incoming: dict):
    conflicts = {}
    for k, v in incoming.items():
        if k in PROFILE_KEYS:
            old = (existing or {}).get(k)
            if old and str(old).strip() and str(old).strip() != str(v).strip():
                conflicts[k] = {"old": old, "new": v}
    return conflicts

def apply_pending_if_confirmed(user_id: int, record: dict, user_text: str):
    """
    Подтверждение обновлений: «обнови/да/верно/подтверждаю/ок/окей» → вливаем pending_changes в профиль.
    """
    if not record or not record.get("pending_changes"):
        return False
    t = (user_text or "").lower()
    if re.search(r"\b(обнови|обновляем|обновлять|да|верно|подтверждаю|подтверди|ок|okay|окей|принято)\b", t):
        updates = record.get("pending_changes", {})
        if isinstance(updates, dict) and updates:
            to_set = {**updates, "pending_changes": {}}
            update_user_data(user_id, to_set)
            return True
    return False

# --- Валидация контакта: не принимаем короткие цифры «838252» как номер
def is_valid_contact(value: str) -> bool:
    if not value:
        return False
    v = value.strip()
    if re.fullmatch(r"@[\w\d_]{4,}", v):
        return True
    if re.fullmatch(r"\+7\d{10}", v):
        return True
    if re.fullmatch(r"\d{10}", v):
        return True
    if re.fullmatch(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", v):
        return True
    return False
# [ЧАСТЬ 3/4] СЦЕНАРИИ / КНОПКИ / ПРЕЗЕНТАЦИЯ / ТАРИФЫ / ФОРМЫ
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg") if os.path.exists("images/photo2.jpg") else None
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7, даже когда ты спишь.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов, автосервисов и салонов красоты. Они отвечают, продают, фиксируют контакты и строят доверие.\n\n"
        "Вот 5 живых примеров, которые уже работают:\n"
        "🛋 @SofaMasterBot — мебельная студия\n"
        "🚘 @DetailingShowroomBot — детейлинг-центр\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "🎓 @santafe2025_bot — детский сад\n"
        "💇 @DariaHairProBot — бьюти-мастер + онлайн-запись\n\n"
        "📌 Каждый бот:\n"
        "• работает без усталости\n"
        "• сохраняет страницу и настройки\n"
        "• отвечает на вопросы\n"
        "• ведёт к действию — мягко и чётко\n\n"
        "Хочешь такого же? Жми любую кнопку ниже, и я возьму всё на себя ✍️"
    )
    if photo:
        await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)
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
        await call.message.answer("📸 Это реальные отзывы клиентов. Хочешь так же — нажми «Заявка».")
    else:
        await call.message.answer("⚠️ Отзывы не найдены — проверь папку /images/reviews")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    text = (
        "📍 <b>Где уже используют ботов:</b>\n\n"
        "🧸 Детские сады • 💇 Салоны красоты • 🚘 Автосервисы • 🎓 Онлайн-школы\n"
        "🛋 Мебельные студии • 🧰 Ремонт и отделка • 🏠 Недвижимость\n"
        "📦 Маркетплейсы • ⚖️ Юристы • 🐾 Ветклиники • ☕ Кофейни и др.\n\n"
        "<b>Зачем?</b>\n"
        "— Чтобы заявки шли 24/7\n"
        "— Чтобы не терять клиентов\n"
        "— Чтобы не отвечать вручную\n"
        "— Чтобы продавать, даже когда вы спите\n\n"
        "⏳ <i>Пока вы думаете — конкуренты уже автоматизируют продажи.</i>"
    )
    await call.message.answer(text)

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💰 <b>Тарифы — простым языком</b>\n\n"
        "🟢 <b>Матрос — 15 000 ₽</b>\n"
        "• Крепкий базовый бот: форма заявки, память, отзывы, кнопки\n"
        "• Красивый визуал + таблицы Google\n"
        "• Быстрый запуск — чтобы уже завтра пошли лиды\n\n"
        "🔵 <b>Капитан — 30 000 ₽</b>\n"
        "• Всё из Матроса\n"
        "• + ИИ-диалог: сам отвечает, ведёт общение и уточняет факты\n"
        "• + Ответ «Кто я?» по базе, умные подсказки\n\n"
        "🟠 <b>Бизнес — 50 000 ₽</b>\n"
        "• Всё из Капитана\n"
        "• + Онлайн-запись, напоминания, лимиты\n"
        "• + Расширенная аналитика в таблицах\n\n"
        "🟣 <b>Адмирал — 75 000 ₽</b>\n"
        "• Всё из Бизнеса\n"
        "• + Интеграции (CRM/оплаты), мини-админка, сегменты\n"
        "• + Сложные сценарии, A/B-скрипты\n\n"
        "🏆 <b>Легенда — от 100 000 ₽</b>\n"
        "• Максимальная кастомизация под нишу и обороты\n"
        "• Продажник-бот с флиртом, юмором и доверием, автоворонки, рассылки\n\n"
        "Если бюджет другой — скажи, подстроюсь и соберу лучшее под задачу 😉"
    )
    await call.message.answer(text)

# ========== FORM (Заявка через диалог) ==========
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (например: Антон)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    name = (msg.text or "").strip()
    await state.update_data(name=name)
    update_user_data(msg.from_user.id, {"name": name})
    await msg.answer("🔎 В какой нише работаешь? (садик, мебель, онлайн-школа, бьюти, автосервис...)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    niche = (msg.text or "").strip()
    await state.update_data(niche=niche)
    update_user_data(msg.from_user.id, {"niche": niche})
    await msg.answer("🎯 Какая цель? (заявки, онлайн-запись, автоматизация общения...)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    goal = (msg.text or "").strip()
    await state.update_data(goal=goal)
    update_user_data(msg.from_user.id, {"goal": goal})
    await msg.answer("🚀 Откуда трафик? (сайт, Instagram, реклама, рекомендации...)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    traffic = (msg.text or "").strip()
    await state.update_data(traffic=traffic)
    update_user_data(msg.from_user.id, {"traffic": traffic})
    await msg.answer("💸 Какой ориентировочный бюджет? (например: 20к / 50к / 100к)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    budget = (msg.text or "").strip()
    await state.update_data(budget=budget)
    update_user_data(msg.from_user.id, {"budget": budget})
    await msg.answer("📲 Контакт для связи — телефон, @ник или почта")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    contact = (msg.text or "").strip()
    if not is_valid_contact(contact):
        await msg.answer("⛔ Похоже, контакта не хватает. Пришли, пожалуйста, @ник, телефон (+7XXXXXXXXXX) или почту ✉️")
        return
    await state.update_data(contact=contact)
    data = await state.get_data()
    update_user_data(msg.from_user.id, {"contact": contact, "has_applied": "✅"})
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
    await msg.answer("✅ Спасибо! Заявка сохранена. Если хочешь — могу сразу записать на удобное время.")
    await state.clear()
# [ЧАСТЬ 4/4] БРОНЬ (строгая), СВОБОДНЫЙ ДИАЛОГ (ПОЛНЫЙ ПРОМПТ), ДЕБАГ, ЗАПУСК
@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Напиши дату и время (например: «завтра 15:00», «15.09 10», «15 сентября 2025 10:30»)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    dt, has_time = parse_user_datetime(msg.text)
    if not dt:
        await msg.answer("⛔ Не поняла дату. Примеры: «завтра 16:00», «15.09 10», «15 сентября 10:30».")
        return
    if not has_time:
        await msg.answer("Поняла дату, а время укажи тоже, пожалуйста (например: 10:00 или 18:30) ⏰")
        return
    update_user_data(msg.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await msg.answer(f"✔ Записала на {dt.strftime('%d.%m.%Y в %H:%M')}. Ближе к дате напомню 😉")
    await state.clear()

# ========== FREE DIALOG — синхрон профиля, конфликты, подтверждение, стиль ==========
@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    text = msg.text or ""

    # 1) сохраним вход
    record = get_user_record(user_id)
    display_name = record.get("name") or (msg.from_user.first_name or "")
    save_chat_message(user_id, display_name, "user", text)

    # 1.1) применим pending при подтверждении
    applied = apply_pending_if_confirmed(user_id, record, text)
    if applied:
        record = get_user_record(user_id)

    # 2) извлечение фактов
    extracted = extract_fields_from_text(text)

    # 3) конфликты и обновления
    pending = record.get("pending_changes", {}) if record else {}
    conflicts = {}
    if extracted:
        conflicts = compute_conflicts(record, extracted)
        direct_updates = {}
        for k, v in extracted.items():
            if k in PROFILE_KEYS and k not in conflicts:
                direct_updates[k] = v
        if direct_updates:
            update_user_data(user_id, direct_updates)

        if conflicts:
            proposal = pending.copy() if isinstance(pending, dict) else {}
            for k, diff in conflicts.items():
                proposal[k] = diff["new"]
            update_user_data(user_id, {"pending_changes": proposal})
            record = get_user_record(user_id)

        if "name" in extracted and "name" not in conflicts:
            display_name = extracted["name"]

    # 4) профиль → контекст
    record = get_user_record(user_id) if not record else record
    profile_parts = []
    for key in ["name","niche","goal","traffic","budget","contact","booking_date","hobby"]:
        val = (record or {}).get(key)
        if val:
            profile_parts.append(f"{key}: {val}")

    conflicts_text = ""
    if conflicts:
        lines = [f"{k}: было «{diff['old']}», сейчас «{diff['new']}». Обновить?" for k, diff in conflicts.items()]
        conflicts_text = "Возможные обновления профиля: " + " | ".join(lines)

    # 5) ПОЛНЫЙ ПРОМПТ ЭЛИАН — НЕ сокращаем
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

    # 6) доп. контекст: профиль, пэндинги, лёгкий «voice booster» для шутливого тона
    context_msgs = []
    if profile_parts:
        context_msgs.append({"role": "assistant", "content": "Контекст профиля клиента: " + "; ".join(profile_parts)})
    if record and record.get("pending_changes"):
        pend_list = [f"{k} → «{v}»" for k, v in record.get("pending_changes", {}).items()]
        if pend_list:
            context_msgs.append({"role": "assistant", "content": "Ожидающие подтверждения изменения профиля: " + "; ".join(pend_list)})
    if conflicts_text:
        context_msgs.append({"role": "assistant", "content": conflicts_text + " Ответь кратко и тепло, попроси подтвердить нужные изменения."})
    # легкий бустер стиля — не меняет системный промпт
    context_msgs.append({"role": "assistant", "content": "Стиль: добавляй лёгкие шутки и метафоры по делу, держи высокий визуал текста, эмодзи ставь к месту и в конце фраз. 😉"})

    history = get_chat_history(user_id)
    messages = [system] + context_msgs + history + [{"role": "user", "content": text}]

    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.8
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Немного перегружена. Давай повторим позже?"

    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)

# ========== DEBUG / RESET ==========
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    rec_copy = dict(record) if record else {}
    if isinstance(rec_copy.get("pending_changes"), dict):
        rec_copy["pending_changes"] = json.dumps(rec_copy["pending_changes"], ensure_ascii=False, indent=2)
    if isinstance(rec_copy.get("extras"), dict):
        rec_copy["extras"] = json.dumps(rec_copy["extras"], ensure_ascii=False, indent=2)
    await msg.answer(
        f"🧠 <b>Память в 'Общая':</b>\n{json.dumps(rec_copy, ensure_ascii=False, indent=2)}\n\n"
        f"🧩 <b>FSM-состояние:</b>\n{session}"
    )

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Ок, сессию обнулила. Можно начать заново!")

# ========== LAUNCH ==========
async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
