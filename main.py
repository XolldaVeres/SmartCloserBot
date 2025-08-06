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
    logging.error("Missing required .env variables")
    raise ValueError("Please set TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON in .env")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_app = sheet.worksheet("Заявки")
sheet_memory = sheet.worksheet("Память")
sheet_schedule = sheet.worksheet("Расписание")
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
def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact", "booking"]
            sheet_memory.append_row(headers)
            headers = sheet_memory.row_values(1)
        if field not in headers:
            headers.append(field)
            sheet_memory.update("A1", [headers])
        records = sheet_memory.get_all_records()
        for idx, row in enumerate(records, start=2):
            if str(row.get("id")) == str(user_id):
                sheet_memory.update_cell(idx, headers.index(field)+1, value)
                return
        new_row = {h: "" for h in headers}
        new_row["id"] = user_id
        new_row[field] = value
        sheet_memory.append_row([new_row.get(h, "") for h in headers])
    except Exception as e:
        logging.error("save_memory error: %s", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_memory error: %s", e)
    return {}

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
        sheet_chat.append_row([now, name, str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_dialog_history(user_id: int, limit=15):
    history = []
    try:
        rows = sheet_chat.get_all_values()[1:]
        user_rows = [r for r in rows if r[2] == str(user_id)]
        for row in user_rows[-limit*2:]:
            role = row[3]; text = row[4]
            if role in ("user", "assistant"):
                history.append({"role": role, "content": text})
    except Exception as e:
        logging.error("get_dialog_history error: %s", e)
    return history

def parse_date(text: str):
    try:
        return dateparser.parse(
            text,
            settings={"TIMEZONE": "Asia/Vladivostok", "TO_TIMEZONE": "Asia/Vladivostok", "PREFER_DATES_FROM": "future"}
        )
    except Exception as e:
        logging.error("parse_date error: %s", e)
        return None

def check_booking_limit(date: datetime):
    try:
        records = sheet_schedule.get_all_records()
        date_str = date.strftime("%Y-%m-%d")
        count = sum(1 for r in records if r.get("date") == date_str)
        return count < 5
    except Exception as e:
        logging.error("check_booking_limit error: %s", e)
        return True

def add_booking(user_id: int, full_name: str, booking_date: datetime):
    try:
        date_str = booking_date.strftime("%Y-%m-%d")
        sheet_schedule.append_row([date_str, user_id, full_name])
    except Exception as e:
        logging.error("add_booking error: %s", e)

def format_date_human(d: datetime):
    return d.strftime("%d.%m.%Y (%A)").replace("Monday","Пн").replace("Tuesday","Вт").replace("Wednesday","Ср").replace("Thursday","Чт").replace("Friday","Пт").replace("Saturday","Сб").replace("Sunday","Вс")
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("👋 Как тебя зовут? (например: Я Геннадий)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await msg.answer("🧩 В какой нише работаешь? (например: онлайн-курсы, бьюти, услуги)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await msg.answer("🎯 Какая цель? (например: автоматизировать заявки, записывать клиентов)")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await msg.answer("📲 Где трафик или клиенты? (инста, сайт, таргет и т.п.)")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await msg.answer("💰 Какой примерный бюджет? (от 10 000 ₽, по договорённости)")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await msg.answer("📞 Оставь контакт — @юзер, телефон или почта")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    data["contact"] = msg.text
    save_memory(msg.from_user.id, "contact", msg.text)
    row = [
        msg.from_user.full_name, msg.from_user.id,
        data.get("name", ""), data.get("niche", ""), data.get("goal", ""),
        data.get("traffic", ""), data.get("budget", ""), data.get("contact", ""),
        data.get("booking", "")
    ]
    sheet_app.append_row(row)
    text = (
        "📥 <b>Новая заявка</b>\n\n"
        f"👤 <b>{msg.from_user.full_name}</b>\n"
        f"🆔 <code>{msg.from_user.id}</code>\n"
        f"📇 Имя: {data.get('name')}\n"
        f"🏷 Ниша: {data.get('niche')}\n"
        f"🎯 Цель: {data.get('goal')}\n"
        f"📲 Трафик: {data.get('traffic')}\n"
        f"💰 Бюджет: {data.get('budget')}\n"
        f"📞 Контакт: {data.get('contact')}\n"
        f"📅 Запись: {data.get('booking', '—')}"
    )
    await bot.send_message(OWNER_ID, text)
    await msg.answer("✅ Спасибо! Заявка сохранена. Я скоро свяжусь с тобой 🙌")
    await state.clear()

@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Когда тебе удобно записаться? (Напиши дату: «завтра», «в пятницу», «через неделю»)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    date = parse_date(msg.text)
    if not date:
        await msg.answer("⚠️ Не понял дату. Попробуй: «завтра», «5 сентября», «через неделю»")
        return
    if not check_booking_limit(date):
        await msg.answer("⛔ Нет свободных мест на этот день. Попробуй другой.")
        return
    add_booking(msg.from_user.id, msg.from_user.full_name, date)
    save_memory(msg.from_user.id, "booking", date.strftime("%Y-%m-%d"))
    await msg.answer(f"✅ Записан на {format_date_human(date)} 🙌")
    await state.clear()
@router.message(Command("apply"))
async def apply_shortcut(msg: Message, state: FSMContext):
    await callback_start_form(CallbackQuery(id="0", from_user=msg.from_user, message=msg), state)

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Я всё забыла. Можем начать сначала!")

@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    memory = get_memory(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"🧠 Память:\n{memory}\n\n📦 Сессия:\n{session}")

@router.callback_query(F.data == "faq")
async def faq_handler(call: CallbackQuery, state: FSMContext):
    await state.update_data(faq=True)
    await call.message.answer(
        "❓ Частые вопросы:\n"
        "1️⃣ Что такое Telegram-бот и зачем он?\n"
        "2️⃣ Как он отвечает сам?\n"
        "3️⃣ Где хранятся заявки?\n"
        "4️⃣ А если клиент забудет про запись?\n"
        "5️⃣ Что если у меня маленький бюджет?\n"
        "6️⃣ Что нужно, чтобы начать?\n"
        "7️⃣ А он точно сработает?\n"
        "👉 Напиши цифру (1–7) или 'выход', чтобы вернуться."
    )

@router.message(F.text.regexp(r"^[1-7]$"))
async def faq_response(msg: Message, state: FSMContext):
    answers = {
        "1": "🧠 Telegram-бот — это умный помощник, который собирает клиентов, показывает услуги, записывает и напоминает.",
        "2": "🤖 Мы подключаем OpenAI — бот общается с клиентом, как человек. Он не просто отвечает — он ведёт разговор.",
        "3": "📊 Все данные уходят в Google Таблицы. У тебя всегда есть список клиентов под рукой.",
        "4": "🔔 Бот сам напоминает за 1–2 часа до визита. Никто не забудет.",
        "5": "📉 Напиши — подберём решение от 10 000 ₽. Начать можно даже с мини-бота.",
        "6": "🧩 Нужно просто описать свою нишу, задачу и бюджет. Остальное мы сделаем.",
        "7": "✅ Да. У нас десятки кейсов. Люди получают заявки уже с первого дня.",
    }
    await msg.answer(answers[msg.text])

@router.message(F.text.lower() == "выход")
async def faq_exit(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("📲 Главное меню", reply_markup=main_keyboard)

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💼 <b>Telegram-боты под ключ</b>\n\n"
        "🔹 <b>LITE — от 10 000 ₽</b>\n"
        "Простой бот для сбора заявок прямо в Telegram. Всё сохраняется в таблицу.\n\n"
        "🔹 <b>STARTER — 20 000 ₽</b>\n"
        "Бот с AI-ответами, памятью, сбором контактов. Сам отвечает на вопросы.\n\n"
        "🔹 <b>BUSINESS — 30 000 ₽</b>\n"
        "Добавим расписание, напоминания, полную автоматизацию записи.\n\n"
        "🔹 <b>PRO — 50 000 ₽</b>\n"
        "Подключение CRM, адаптация под нишу, админ-панель, кастомные функции.\n\n"
        "🔹 <b>ULTIMATE — 70 000 ₽</b>\n"
        "Всё включено. Как сотрудник: продаёт, отвечает, записывает, напоминает.\n\n"
        "📉 Бюджет меньше? Напиши — подберём решение лично.\n"
        "💬 По всем вопросам: <b>@CVmorion</b>"
    )
    await call.message.answer(text)

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    await call.message.answer(
        "📍 Где применим бот?\n\n"
        "• Репетиторы и коучи\n"
        "• Парикмахеры и салоны красоты\n"
        "• Автосервисы и детейлинг\n"
        "• Онлайн-запись на приём\n"
        "• Курсы, школы, студии\n\n"
        "✨ Любая ниша, где есть клиенты — бот справится лучше человека."
    )

@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    try:
        media = [
            FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)
        ]
        await bot.send_media_group(call.from_user.id, [InputMediaPhoto(media=f) for f in media])
        await call.message.answer("📸 Вот реальные отзывы наших клиентов 💬")
    except Exception as e:
        await call.message.answer("⚠️ Не удалось загрузить отзывы.")
        logging.error("feedback error: %s", e)

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🌟 <b>Привет, я — Telegram-ассистентка Элиан!</b>\n\n"
        "Я принимаю заявки, общаюсь с клиентами и записываю на приём.\n\n"
        "🎁 <b>Акция для первых 3 клиентов:</b> сделаю бота от 10 000 ₽!\n\n"
        "Нажми кнопку ниже и расскажи о себе ⤵️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.message()
async def free_chat(msg: Message, state: FSMContext):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", msg.from_user.first_name)
        extracted = extract_fields_from_text(msg.text)
        for key, val in extracted.items():
            save_memory(msg.from_user.id, key, val)
        save_chat_message(msg.from_user.id, name, "user", msg.text)

        history = get_dialog_history(msg.from_user.id)
        system = {
            "role": "system",
            "content": f"Ты — Telegram-ассистентка Элиан. Уверенная, тёплая и умная. Помни прошлое, строй диалог по смыслу. Если клиент готов — веди к заявке или предложи записаться."
        }
        messages = [system] + history + [{"role": "user", "content": msg.text}]
        r = openai.chat.completions.create(model="gpt-4", messages=messages, temperature=0.8)
        reply = r.choices[0].message.content.strip()
        save_chat_message(msg.from_user.id, name, "assistant", reply)
        await msg.answer(reply)
    except Exception as e:
        await msg.answer("⚠️ Упс, что-то пошло не так.")
        logging.error("free_chat error: %s", e)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
