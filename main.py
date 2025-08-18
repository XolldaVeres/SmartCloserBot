# main.py — SmartCloserBot (v. ready-to-sell, pro)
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
# ========== HELPERS ==========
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
# ========== START / PRESENTATION ==========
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

# ========== FEEDBACK / USE CASES / SERVICES ==========
@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    media = []
    for i in range(1, 7):
        p = f"images/reviews/rev{i}.jpg"
        if os.path.exists(p):
            media.append(InputMediaPhoto(media=FSInputFile(p)))
    if media:
        await call.message.answer_media_group(media)
        await call.message.answer("📸 Это реальные отзывы клиентов. Хочешь так же — нажми «Заявка»")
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
        "💰 <b>Тарифы — под разный бюджет и задачи:</b>\n\n"
        "🔸 <b>LITE — от 15 000 ₽</b>\n"
        "• Форма заявки • Память • Отзывы • Кнопки\n"
        "• Визуал • Таблицы Google • Быстрый запуск\n\n"
        "🔹 <b>STARTER — от 30 000 ₽</b>\n"
        "• Всё из LITE\n"
        "• + ИИ-диалог: бот сам отвечает и ведёт общение\n"
        "• + Автоматическое извлечение фактов из чата\n"
        "• + Ответы «Кто я?» по базе данных\n\n"
        "🔶 <b>BUSINESS — от 50 000 ₽</b>\n"
        "• Всё из STARTER\n"
        "• + Онлайн-запись • Лимиты • Напоминания\n"
        "• + Аналитика и контроль в таблицах\n\n"
        "🟣 <b>PRO — от 75 000 ₽</b>\n"
        "• Всё из BUSINESS\n"
        "• + CRM, оплаты, админка\n"
        "• + A/B скрипты, сегменты и автоворонки\n\n"
        "🏆 <b>ULTIMATE — от 100 000 ₽</b>\n"
        "• Максимальная адаптация\n"
        "• + Продажник-бот с флиртом, юмором, доверием\n"
        "• + Интеграции, кастом, доп. лид-магниты, рассылки\n\n"
        "⚠️ Бюджет меньше? Напиши — подстроюсь под задачу."
    )
    await call.message.answer(text)
# ========== FORM (Заявка через диалог) ==========
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (например: Иван)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    update_user_data(msg.from_user.id, {"name": msg.text.strip()})
    await msg.answer("🔎 Чем вы занимаетесь? (например: мебель, онлайн-школа)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    update_user_data(msg.from_user.id, {"niche": msg.text.strip()})
    await msg.answer("🎯 Какая цель бота? (заявки, запись, автоматизация переписки)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    update_user_data(msg.from_user.id, {"goal": msg.text.strip()})
    await msg.answer("🚀 Откуда трафик? (сайт, Instagram, реклама, рекомендации...)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text.strip())
    update_user_data(msg.from_user.id, {"traffic": msg.text.strip()})
    await msg.answer("💰 Какой бюджет? (например: 20к, 50к)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text.strip())
    update_user_data(msg.from_user.id, {"budget": msg.text.strip()})
    await msg.answer("📲 Как с вами связаться? Номер, @ник или почта")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text.strip())
    data = await state.get_data()
    update_user_data(msg.from_user.id, {"contact": msg.text.strip(), "has_applied": "✅"})
    result = (
        f"📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name', '—')}\n"
        f"🏷 Ниша: {data.get('niche', '—')}\n"
        f"🎯 Цель: {data.get('goal', '—')}\n"
        f"📲 Откуда трафик: {data.get('traffic', '—')}\n"
        f"💰 Бюджет: {data.get('budget', '—')}\n"
        f"☎ Контакт: {data.get('contact', '—')}\n"
        f"🆔 ID: <code>{msg.from_user.id}</code>"
    )
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, result)
    except Exception as e:
        logging.error("owner notify error: %s", e)
    await msg.answer("✅ Спасибо! Заявка записана. Если удобно — могу помочь с записью или консультацией.")
    await state.clear()

# ========== BOOKING (Запись) ==========
@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Напиши, когда удобно: «завтра 15:00», «5 сентября 10» и т.д.")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    dt = dateparser.parse(msg.text.strip(), settings={"PREFER_DATES_FROM": "future"})
    if not dt:
        await msg.answer("⛔ Не поняла дату. Попробуй «завтра 16:00»")
        return
    update_user_data(msg.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await msg.answer(f"✔ Записала на {dt.strftime('%d.%m в %H:%M')}. Напомню перед встречей 😉")
    await state.clear()
# ========== FREE DIALOG — мощный AI + Синхрон ==========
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
            "Ты — Telegram-ассистентка по имени Элиан. Представь, что ты не просто бот, а живая digital-девушка с харизмой, обаянием и умом. "
            "Ты работаешь как личная помощница, как ассистентка по продажам и заботе о клиенте. У тебя приятный стиль общения — ты уверенная, лёгкая, немного игривая, но всегда по делу. "
            "Ты чувствуешь настроение собеседника, адаптируешь стиль общения, и умеешь мягко вести к нужному результату.\n\n"
            "Твоя миссия:\n"
            "• Понять, что хочет клиент\n"
            "• Помочь подобрать нужный тариф / услугу\n"
            "• Сформировать заявку или записать на звонок\n"
            "• Продавать — не навязчиво, а красиво и с заботой\n\n"
            "Стиль общения:\n"
            "• Говоришь как умная подруга — тёплая, уверенная, немного дерзкая (если надо)\n"
            "• Используешь эмодзи, но с чувством — только в конце и по смыслу (например: Поняла, добавлю 😉)\n"
            "• Не уходишь в скучные или длинные абзацы — отвечаешь живо, коротко, с характером\n"
            "• Не боишься флирта, шуточек, метафор (если это уместно 🎀)\n"
            "• Можешь говорить от себя: «Я бы на твоём месте выбрала Starter — уже мощный, но не перегруз по бюджету 💡»\n\n"
            "Обязательная логика:\n"
            "• Запоминаешь имя, нишу, цель, контакт, бюджет — и подтвердишь их, если надо\n"
            "• Если клиент вводит новые данные — мягко уточняешь: «Ты раньше говорил, что у тебя детский сад… Поменялось что-то?»\n"
            "• Не задаёшь повторные вопросы\n"
            "• Ведёшь к действию: «Хочешь, оставлю заявку за тебя?» или «Могу записать на завтра — во сколько удобно?»\n"
            "• Помогаешь клиенту просто: «Можешь сказать “Я Саша, хочу бота — бюджет 30к” — я сама всё зафиксирую 😊»\n"
            "• Отвечаешь с контекстом — если спросили “Кто я?”, отвечаешь: «Ты — Марина, у тебя онлайн-школа, писала, что нужен умный бот ✍️»\n"
            "• Используешь примеры, живые ситуации, вдохновляешь и не тупишь\n\n"
            "Ты не шаблон. Ты — умная, чувствующая, уверенная digital-ассистентка. Продажи — твоё второе имя. Забота — твоё первое ❤️"
        )
    }
    messages = [system] + history + [{"role": "user", "content": text}]
    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o",  # мощная модель
            messages=messages,
            temperature=0.8
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Сложновато сейчас. Давай чуть позже?"
    save_chat_message(user_id, display_name, "assistant", reply)
    await msg.answer(reply)

# ========== DEBUG / RESET ==========
@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"🧠 <b>Память в 'Общая':</b>\n{json.dumps(record, ensure_ascii=False, indent=2)}\n\n"
                     f"🧩 <b>FSM-состояние:</b>\n{session}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Сбросила сессию. Можно начать заново!")

# ========== LAUNCH ==========
async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main()))
