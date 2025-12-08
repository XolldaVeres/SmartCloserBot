# [ЧАСТЬ 1/4] main.py — SmartCloserBot (pro, sync+context+anti-template+robust-booking)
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
    booking = State()  # внутри booking будем использовать буфер pending_date/pending_time в FSM

# ========== UI ==========
main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])
# [ЧАСТЬ 2/4] HELPERS, ПАМЯТЬ, СИНХРОНИЗАЦИЯ, ПАРСИНГ ДАТ (robust), АНТИ-ШАБЛОН СТИЛЯ
def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def find_row(sheet_ws, col_index, value):
    data = sheet_ws.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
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

# ========= ВАЛИДАЦИЯ КОНТАКТА =========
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

# ========= ДАТЫ/ВРЕМЯ: ДЕТЕКТОРЫ КОМПОНЕНТОВ =========
WEEKDAYS = "понедельник|вторник|среду|среда|четверг|пятницу|пятница|субботу|суббота|воскресенье|воскресенье".split("|")
MONTHS = "январ|феврал|март|апрел|ма[ея]|июн|июл|август|сентябр|октябр|ноябр|декабр".split("|")

def has_time_component(raw: str) -> bool:
    t = (raw or "").lower()
    if re.search(r"\b(\d{1,2})[:.](\d{2})\b", t):  # 10:30 или 10.30
        return True
    if re.search(r"\b(в|к|на)\s*\d{1,2}(\s*час(а|ов)?)?\b", t):  # в 10 / к 9
        return True
    return False

def has_date_component(raw: str) -> bool:
    t = (raw or "").lower()
    if re.search(r"\b(сегодня|завтра|послезавтра|посл[её]-?завтра)\b", t):
        return True
    if re.search(r"\bчерез\s+\d+\s+(д(ень|ня|ней)|недел(ю|и|ь)|месяц|месяца|месяцев)\b", t):
        return True
    if any(w in t for w in WEEKDAYS):
        return True
    if any(re.search(m, t) for m in MONTHS):
        return True
    if re.search(r"\b\d{1,2}([./-]\d{1,2})?([./-]\d{2,4})?\b", t):  # 12, 12.09, 12/09/2025
        return True
    return False

# ========= ПАРСИНГ ДАТЫ/ВРЕМЕНИ С РЕЗУЛЬТАТОМ И ФЛАГАМИ =========
def parse_user_datetime(raw: str):
    """
    Возвращает (dt, has_date, has_time).
    dt может быть None, если парсер не справился.
    Мы отдельно считаем has_date/has_time из исходной фразы, чтобы не полагаться на «сегодня по умолчанию».
    """
    try:
        text = (raw or "").strip().lower()
        text = re.sub(r"(\d{1,2})\s*го\b", r"\1", text, flags=re.IGNORECASE)
        settings = {
            "PREFER_DATES_FROM": "future",
            "DATE_ORDER": "DMY",
            "RELATIVE_BASE": datetime.now(TZ),
        }
        dt = dateparser.parse(text, languages=["ru","en"], settings=settings)
        return dt, has_date_component(raw), has_time_component(raw)
    except Exception as e:
        logging.error("parse_user_datetime error: %s", e)
        return None, has_date_component(raw), has_time_component(raw)

# ========= СИНХРОНИЗАЦИЯ ПРОФИЛЯ / КОНФЛИКТЫ =========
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

# ========= АНТИ-ШАБЛОН — короткие правила вариативности (НЕ заменяют основной промпт) =========
def style_nudge():
    return (
        "Стиль ответа: будь естественной и разнообразной. Избегай одного и того же шаблона. "
        "Держи 2–5 коротких предложений; иногда 1 абзац, иногда 2. "
        "Можешь чередовать: мини-совет, 2–3 варианта, уточняющий вопрос. Эмодзи ставь к месту, в конце фразы. 😉"
    )
# [ЧАСТЬ 3/4] СЦЕНАРИИ / КНОПКИ / ТАРИФЫ / ФОРМЫ / БРОНЬ (ROBUST SLOT FILLING)
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg") if os.path.exists("images/photo2.jpg") else None

    caption = (
        "💎 Привет! Я — презентационный Telegram-бот.\n"
        "Моя задача — показать, какие проекты уже собраны и как я могу работать для твоего бизнеса 24/7.\n\n"
        "Вот примеры реальных ботов:\n"
        "💆‍♂️ @myMassageSoulBot — запись на массаж, расписание, прайс\n"
        "🔮 @mySoulTarotBot — расклады, консультации, автоматические ответы\n"
        "📩 @myClientFlowBot — приём заявок + сохранение в Google-таблицу\n"
        "🛋 @SofaMasterBot — бот для мебельной студии\n"
        "🚘 @DetailingShowroomBot — бот для детейлинг-центра\n"
        "💇‍♀️ @DariaHairProBot — онлайн-запись для бьюти-мастера\n"
        "☕ SimpleCRMbot — мини-CRM для заявок и клиентов\n"
        "🎀 @SmartCloser15Bot — бот-презентация услуг и бизнесов\n"
        "✝ ChurchTimebot — информационный бот\n\n"
        "📌 Все боты:\n"
        "• работают автономно 24/7\n"
        "• отвечают клиентам\n"
        "• собирают заявки\n"
        "• повышают доверие и продажи\n\n"
        "Хочешь такого же? Жми кнопку ниже — соберу твоего бота под ключ ✍️"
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

# ========== BOOKING (РОБОСТ ЛОГИКА С БУФЕРОМ ДАТЫ/ВРЕМЕНИ) ==========
@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await state.update_data(pending_date=None, pending_time=None)
    await call.message.answer("📅 Напиши дату и время (например: «завтра 15:00», «послезавтра 10», «15.09 10:30», «через две недели 12:00»)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    user_id = msg.from_user.id
    raw = msg.text or ""
    dt, has_date, has_time = parse_user_datetime(raw)
    data = await state.get_data()
    p_date = data.get("pending_date")
    p_time = data.get("pending_time")

    # Если пользователь дал и дату и время в одном сообщении — фиксируем сразу
    if dt and has_date and has_time:
        update_user_data(user_id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
        await msg.answer(f"✔ Записала на {dt.strftime('%d.%m.%Y в %H:%M')}. Ближе к дате напомню 😉")
        await state.clear()
        return

    # Если есть только дата — спросим время и запомним дату в буфер
    if dt and has_date and not has_time:
        await state.update_data(pending_date=dt.strftime("%Y-%m-%d"))
        await msg.answer("Поняла дату, а время укажи тоже, пожалуйста (например: 10:00 или 18:30) ⏰")
        return

    # Если есть только время — если ранее уже есть дата в буфере, объединяем; иначе попросим дату
    if has_time and not has_date:
        if p_date:
            # соберём datetime из буфера даты + этого времени
            tmatch = re.search(r"(\d{1,2})[:.](\d{2})", raw)
            if tmatch:
                hh, mm = tmatch.group(1), tmatch.group(2)
            else:
                # «в 10» → 10:00
                tmatch2 = re.search(r"\b(в|к|на)\s*(\d{1,2})\b", raw)
                hour = tmatch2.group(2) if tmatch2 else "10"
                hh, mm = hour, "00"
            try:
                dt_final = datetime.strptime(f"{p_date} {hh}:{mm}", "%Y-%m-%d %H:%M")
                dt_final = TZ.localize(dt_final).astimezone(TZ).replace(tzinfo=None)
            except Exception:
                dt_final = None
            if dt_final:
                update_user_data(user_id, {"booking_date": dt_final.strftime("%Y-%m-%d %H:%M")})
                await msg.answer(f"✔ Записала на {dt_final.strftime('%d.%m.%Y в %H:%M')}. Ближе к дате напомню 😉")
                await state.clear()
                return
        # буфера нет — попросим дату
        await msg.answer("Поняла время, а дату тоже назови, пожалуйста (например: завтра / 15.09 / через две недели) 📅")
        return

    # Ничего уверенно не узнали — уточняем оба компонента
    await msg.answer("Чтобы записать, нужна дата и время. Примеры: «завтра 15:00», «15.09 10», «через две недели 12:00».")
# [ЧАСТЬ 4/4] СВОБОДНЫЙ ДИАЛОГ (ЭЛИАН — ПОЛНЫЙ ПРОМПТ), ДЕБАГ, ЗАПУСК
@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    text = msg.text or ""

    # История и профиль
    record = get_user_record(user_id)
    display_name = record.get("name") or (msg.from_user.first_name or "")
    save_chat_message(user_id, display_name, "user", text)

    # Применим pending при подтверждении
    applied = apply_pending_if_confirmed(user_id, record, text)
    if applied:
        record = get_user_record(user_id)

    # Извлечём факты и синхронизируем
    extracted = extract_fields_from_text(text)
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

    # Профиль → контекст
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

    # ПОЛНЫЙ ПРОМПТ ЭЛИАН — НЕ сокращать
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

    # Доп. контекст: профиль, пэндинги, стиль-нюдж (антишаблон)
    context_msgs = []
    if profile_parts:
        context_msgs.append({"role": "assistant", "content": "Контекст профиля клиента: " + "; ".join(profile_parts)})
    if record and record.get("pending_changes"):
        pend_list = [f"{k} → «{v}»" for k, v in record.get("pending_changes", {}).items()]
        if pend_list:
            context_msgs.append({"role": "assistant", "content": "Ожидающие подтверждения изменения профиля: " + "; ".join(pend_list)})
    if conflicts_text:
        context_msgs.append({"role": "assistant", "content": conflicts_text + " Ответь кратко и тепло, попроси подтвердить нужные изменения."})
    context_msgs.append({"role": "assistant", "content": style_nudge()})

    history = get_chat_history(user_id)
    messages = [system] + context_msgs + history + [{"role": "user", "content": text}]

    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.9,
            top_p=0.9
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
