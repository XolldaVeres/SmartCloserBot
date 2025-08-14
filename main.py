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
    logging.error("❌ Отсутствуют переменные окружения в .env")
    raise ValueError("⚠️ Заполни все переменные: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON")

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

def find_row(sheet, col_index, value):
    data = sheet.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    return ["id", "full_name", "name", "niche", "goal", "traffic", "budget", "contact", "booking_date", "has_applied", "created_at", "updated_at"]

def get_user_record(user_id: int) -> dict:
    try:
        records = sheet_data.get_all_records()
        for row in records:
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
            sheet_data.update(f"A{row_index}", [row])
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
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        now = now_str()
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
@router.message(Command("start"))
async def start(message: Message):
    text = (
        "👋 Привет! Я — SmartCloser, твой Telegram-ассистент для бизнеса.\n\n"
        "💡 Могу собрать заявку, запомнить информацию, ответить на вопрос, сохранить контакт — и даже понять, чего ты хочешь, без формы.\n\n"
        "Вот что умею:\n"
        "✍️ Оставить заявку\n📅 Записаться на консультацию\n🧾 Посмотреть отзывы\n💰 Узнать цены\n📍 Посмотреть где используется\n\n"
        "Выбери нужное ниже 👇"
    )
    await message.answer(text, reply_markup=main_keyboard)

@router.callback_query(F.data == "feedback")
async def feedback(call: CallbackQuery):
    photos = []
    for i in range(1, 7):
        path = f"images/reviews/phot{i}.jpg"
        if os.path.exists(path):
            photos.append(InputMediaPhoto(media=FSInputFile(path)))
    if photos:
        await call.message.answer_media_group(media=photos)
    else:
        await call.message.answer("⚠️ Отзывы не найдены")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    await call.message.answer(
        "📍 <b>Где применяются такие боты?</b>\n\n"
        "🔹 Студии, мастера, коучи, салоны, юристы, реклама, инфобизнес, обучение, продажа товаров и услуг...\n"
        "🔹 Автосервисы, ремонты, недвижимость, медицина, услуги, репетиторы, и др.\n\n"
        "⚡ Один клиент получил 34 заявки за 2 недели.\n\n"
        "📉 Твои конкуренты уже используют Telegram-ботов.\n"
        "⏳ Не упусти шанс автоматизировать заявки и обогнать рынок.\n\n"
        "🔥 Напиши, если хочешь такого же."
    )

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    await call.message.answer(
        "💰 <b>Тарифы</b>\n\n"
        "🔸 LITE — от 15 000 ₽\n"
        "🔸 STARTER — от 30 000 ₽\n"
        "🔸 BUSINESS — от 50 000 ₽\n"
        "🔸 PRO — от 75 000 ₽\n"
        "🔸 ULTIMATE — от 100 000 ₽\n\n"
        "📌 Итоговая стоимость рассчитывается индивидуально.\n"
        "💬 Можно обсудить, подстроимся под твой бюджет 💡"
    )
@router.callback_query(F.data == "start_form")
async def start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🔎 Какая у тебя ниша?")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(message: Message, state: FSMContext):
    await state.update_data(niche=message.text)
    await message.answer("🎯 Какая цель у тебя?")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await message.answer("🚀 Откуда трафик?")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(message: Message, state: FSMContext):
    await state.update_data(traffic=message.text)
    await message.answer("💸 Какой бюджет?")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    await message.answer("📲 Контакт для связи (номер, ник или почта)?")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()
    update_user_data(message.from_user.id, {**data, "has_applied": "✅"})
    await message.answer("✅ Спасибо! Заявка сохранена.")
    await state.clear()

@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Напиши дату и время, когда хочешь записаться (например: завтра в 15:00)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def form_booking(message: Message, state: FSMContext):
    dt = dateparser.parse(message.text, languages=["ru"])
    if not dt:
        await message.answer("⛔ Не понял дату, напиши снова (пример: понедельник 18:00)")
        return
    update_user_data(message.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await message.answer("✅ Записал! Мы свяжемся с тобой ближе к дате.")
    await state.clear()

@router.message()
async def chat_handler(message: Message):
    user_id = message.from_user.id
    full_name = message.from_user.full_name
    text = message.text
    save_chat_message(user_id, full_name, "user", text)
    extracted = extract_fields_from_text(text)
    if extracted:
        update_user_data(user_id, extracted)
    history = get_chat_history(user_id)
    if not history:
        history = [{"role": "system", "content": "Ты — бизнес-ассистент. Отвечай кратко и по делу."}]
    history.append({"role": "user", "content": text})
    try:
        res = openai.ChatCompletion.create(model="gpt-3.5-turbo", messages=history)
        reply = res.choices[0].message["content"]
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Ошибка при обращении к AI"
    save_chat_message(user_id, full_name, "assistant", reply)
    await message.answer(reply)
async def main():
    try:
        logging.info("🚀 Бот запускается...")
        await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
    except Exception as e:
        logging.error("❌ Ошибка запуска: %s", e)

if __name__ == "__main__":
    asyncio.run(main())
