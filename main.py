import os, json, asyncio, re
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import gspread, openai, pytz

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = json.loads(os.getenv("CREDENTIALS_JSON"))

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(CREDENTIALS_JSON)
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_app = sheet.worksheet("Заявки")
sheet_memory = sheet.worksheet("Память")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Узнать услуги и цены", callback_data="services")]
])

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact"]
            sheet_memory.append_row(headers)
        if field not in headers:
            headers.append(field)
            sheet_memory.update("A1", [headers])
        idx = headers.index(field) + 1
        recs = sheet_memory.get_all_records()
        for i, row in enumerate(recs, start=2):
            if str(row.get("id")) == str(user_id):
                sheet_memory.update_cell(i, idx, value)
                return
        new = {h: "" for h in headers}
        new["id"] = user_id
        new[field] = value
        vals = [new[h] for h in headers]
        sheet_memory.append_row(vals)
    except Exception as e:
        print("save_memory error:", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except:
        pass
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

def extract_fields_from_text(text: str):
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|занимаюсь|мы)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот)",
        "traffic": r"(instagram|сайт|трафик)",
        "budget": r"(до|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    res = {}
    for k, p in patterns.items():
        m = re.search(p, text, re.IGNORECASE)
        if m: res[k] = m.group(0).strip()
    return res

@router.message(Command("start"))
async def cmd_start(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    txt = (
        "💎 Привет, солнце 🌞\n\n"
        "Я — твой AI‑ассистент Элиан, умный и харизматичный бот‑презентатор.\n\n"
        "Вот 3 готовых кейса:\n"
        "🛋 @SofaMasterBot — студия диванов\n"
        "🚘 @DetailingShowroomBot — авто‑детейлинг\n"
        "🎀 @SmartCloser15Bot — я, презентационная Элиан\n\n"
        "📌 Они работают полностью автоматически:\n"
        "✅ принимают заявки 24/7\n"
        "✅ подбирают время, напоминают клиенту\n"
        "✅ ведут чат, таблицы, расписание\n"
        "✅ отвечают как живой менеджер\n\n"
        "Выбери действие ⤵️"
    )
    await msg.answer_photo(photo, caption=txt, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def cb_start_form(c: CallbackQuery, state: FSMContext):
    await c.message.answer("Как тебя зовут? 🙂")
    await state.set_state(Form.name)
    await c.answer()

# — одинаковые хендлеры на все стадии — сохрани упрощённо
# ... name→niche→goal→traffic→budget→contact как раньше,
# в финале — запишет в sheet_app и пришлёт оффер

@router.callback_query(F.data == "services")
async def cb_services(c: CallbackQuery, state: FSMContext):
    txt = (
        "Вот наши пакеты:\n\n"
        "🔥 STARTER — 30 000 ₽ (заявки + AI‑ответы)\n"
        "🚀 BUSINESS — 45 000 ₽ (+расписание)\n"
        "👑 ULTIMATE — 75 000 ₽ (+оплата, CRM)\n"
        "⚠️ Акция: теперь от 30 000 вместо 150 000\n"
        "Бонусы: −5 000 за друга, −3 000 за упоминание нас\n\n"
        "Хочешь? Жми ✍️ Оставить заявку"
    )
    await c.message.answer(txt)
    await c.answer()

@router.callback_query(F.data == "chat")
async def cb_chat(c: CallbackQuery, state: FSMContext):
    await c.message.answer("Пиши — я слушаю 😊")
    await c.answer()

@router.message()
async def free_chat(msg: Message, state: FSMContext):
    memory = get_memory(msg.from_user.id)
    name = memory.get("name", "")
    context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
    prompt = [
        {"role": "system", "content": (
            "Ты — AI‑ассистент Элиан, умная, тёплая, с юмором… "
            "Используй контекст пользователя: " + context
        )},
        {"role": "user", "content": msg.text}
    ]
    save_chat_message(msg.from_user.id, name, msg.text)
    for k, v in extract_fields_from_text(msg.text).items():
        save_memory(msg.from_user.id, k, v)
    try:
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.8)
        await msg.answer(r.choices[0].message.content)
    except Exception:
        await msg.answer("⚠️ Упс, что‑то не так… Попробуй позже.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
