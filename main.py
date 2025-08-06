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
    raise ValueError("Missing required .env variables")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_data = sheet.worksheet("Общая")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

MAX_BOOKINGS_PER_DAY = 5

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
def get_all_records(sheet):
    try:
        return sheet.get_all_records()
    except Exception as e:
        logging.error("get_all_records error: %s", e)
        return []

def update_user_data(user_id: int, updates: dict):
    try:
        records = get_all_records(sheet_data)
        headers = sheet_data.row_values(1)
        found = False
        for idx, row in enumerate(records, start=2):
            if str(row.get("id")) == str(user_id):
                for key, value in updates.items():
                    if key not in headers:
                        headers.append(key)
                        sheet_data.update("A1", [headers])
                    col = headers.index(key) + 1
                    sheet_data.update_cell(idx, col, value)
                sheet_data.update_cell(idx, headers.index("updated_at")+1, datetime.now(TZ).strftime("%Y-%m-%d %H:%M"))
                found = True
                break
        if not found:
            new_row = {h: "" for h in headers}
            new_row.update({
                "id": str(user_id),
                "full_name": updates.get("full_name", ""),
                "created_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
                "updated_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
            })
            new_row.update(updates)
            values = [new_row.get(h, "") for h in headers]
            sheet_data.append_row(values)
    except Exception as e:
        logging.error("update_user_data error: %s", e)

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
        sheet_chat.append_row([now, name, str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_chat_history(user_id: int, limit=20):
    try:
        rows = sheet_chat.get_all_values()[1:]
        user_rows = [r for r in rows if r[2] == str(user_id)]
        history = [{"role": r[3], "content": r[4]} for r in user_rows[-limit*2:] if r[3] in ("user", "assistant")]
        return history
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []

def get_user_record(user_id: int):
    try:
        records = get_all_records(sheet_data)
        for row in records:
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}

def parse_date(text: str):
    try:
        return dateparser.parse(
            text,
            settings={"TIMEZONE": "Asia/Vladivostok", "TO_TIMEZONE": "Asia/Vladivostok", "PREFER_DATES_FROM": "future"}
        )
    except Exception as e:
        logging.error("parse_date error: %s", e)
        return None

def count_bookings_on_date(date: datetime):
    try:
        records = get_all_records(sheet_data)
        date_str = date.strftime("%Y-%m-%d")
        return sum(1 for r in records if r.get("booking_date") == date_str)
    except Exception as e:
        logging.error("count_bookings error: %s", e)
        return 0

def format_date_human(d: datetime):
    return d.strftime("%d.%m.%Y (%A)").replace("Monday","Пн").replace("Tuesday","Вт").replace("Wednesday","Ср").replace("Thursday","Чт").replace("Friday","Пт").replace("Saturday","Сб").replace("Sunday","Вс")
@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("👋 Как тебя зовут? (например: Я Геннадий)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data(msg.from_user.id, {"name": msg.text})
    await msg.answer("🧩 В какой нише работаешь?")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Какая цель? Что хочешь автоматизировать?")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data(msg.from_user.id, {"goal": msg.text})
    await msg.answer("📲 Где у тебя трафик или клиенты?")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💰 Какой у тебя примерный бюджет?")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📞 Оставь контакт — @юзер, телефон или почта")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    update_user_data(msg.from_user.id, {
        "contact": msg.text,
        "full_name": msg.from_user.full_name,
        "has_applied": "TRUE"
    })
    record = get_user_record(msg.from_user.id)
    text = (
        "📥 <b>Новая заявка</b>\n\n"
        f"👤 <b>{msg.from_user.full_name}</b>\n"
        f"🆔 <code>{msg.from_user.id}</code>\n"
        f"📇 Имя: {record.get('name', '')}\n"
        f"🏷 Ниша: {record.get('niche', '')}\n"
        f"🎯 Цель: {record.get('goal', '')}\n"
        f"📲 Трафик: {record.get('traffic', '')}\n"
        f"💰 Бюджет: {record.get('budget', '')}\n"
        f"📞 Контакт: {record.get('contact', '')}\n"
        f"📅 Запись: {record.get('booking_date', '—')}"
    )
    await bot.send_message(OWNER_ID, text)
    await msg.answer("✅ Спасибо! Заявка сохранена. Я скоро свяжусь с тобой 🙌")
    await state.clear()

@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer(
        "📅 Я могу записать тебя на консультацию.\n\n"
        "Напиши удобную дату — например:\n"
        "«завтра», «через неделю», «5 сентября»"
    )
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    date = parse_date(msg.text)
    if not date:
        await msg.answer("⚠️ Не понял дату. Попробуй: «завтра», «5 сентября», «через неделю»")
        return
    if count_bookings_on_date(date) >= MAX_BOOKINGS_PER_DAY:
        await msg.answer(f"⛔ На {format_date_human(date)} уже все места заняты.\n\n📅 Попробуй записаться на другой день.")
        return
    update_user_data(msg.from_user.id, {
        "booking_date": date.strftime("%Y-%m-%d"),
        "full_name": msg.from_user.full_name
    })
    await msg.answer(f"✅ Записан на {format_date_human(date)} 🙌")
    await state.clear()
@router.message()
async def free_chat(msg: Message, state: FSMContext):
    try:
        record = get_user_record(msg.from_user.id)
        name = record.get("name", msg.from_user.first_name)
        extracted = extract_fields_from_text(msg.text)
        update_user_data(msg.from_user.id, {**extracted, "full_name": msg.from_user.full_name})
        save_chat_message(msg.from_user.id, name, "user", msg.text)

        history = get_chat_history(msg.from_user.id)
        system = {
            "role": "system",
            "content": "Ты — Telegram-ассистентка Элиан. Уверенная, тёплая и умная. Помни прошлое, строй диалог по смыслу. Если клиент готов — веди к заявке или предложи записаться."
        }
        messages = [system] + history + [{"role": "user", "content": msg.text}]
        r = openai.chat.completions.create(model="gpt-4", messages=messages, temperature=0.8)
        reply = r.choices[0].message.content.strip()
        save_chat_message(msg.from_user.id, name, "assistant", reply)
        await msg.answer(reply)
    except Exception as e:
        logging.error("free_chat error: %s", e)
        await msg.answer("⚠️ Упс, что-то пошло не так.")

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

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🌟 <b>Привет, я — Элиан, твоя Telegram-ассистентка!</b>\n\n"
        "Я — будущий отдел продаж, поддержки и презентации. Работаю 24/7 без усталости 😎\n\n"
        "Мои коллеги уже помогают:\n"
        "🛋 @SofaMasterBot — продажа диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг\n"
        "🎀 @SmartCloser15Bot — презентации с AI\n"
        "💇 @DariaHairProBot — мастер красоты\n\n"
        "✅ Принимаю заявки\n✅ Веду диалог\n✅ Записываю\n✅ Напоминаю\n\n"
        "Хочешь такую же помощницу? ✍️ Нажми кнопку и расскажи о себе!\n\n"
        "💬 По всем вопросам: <b>@CVmorion</b>"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
