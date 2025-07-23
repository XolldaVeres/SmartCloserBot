import os, json, asyncio, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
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
sheet_schedule = sheet.worksheet("Расписание")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    need = State()
    portfolio = State()
    interests = State()
    contact = State()
    start_ready = State()

def save_memory(user_id: int, field: str, value: str):
    records = sheet_memory.get_all_records()
    headers = sheet_memory.row_values(1)
    if not headers:
        headers = ["id", "name", "niche", "goal", "traffic", "budget", "need", "portfolio", "interests", "contact", "start_ready"]
        sheet_memory.append_row(headers)
    if field not in headers:
        headers.append(field)
        sheet_memory.update("A1", [headers])

    field_index = headers.index(field) + 1
    for idx, row in enumerate(records, start=2):
        if str(row.get("id")) == str(user_id):
            sheet_memory.update_cell(idx, field_index, value)
            return

    new_row = {h: "" for h in headers}
    new_row["id"] = user_id
    new_row[field] = value
    values = [new_row.get(h, "") for h in headers]
    sheet_memory.append_row(values)

def get_memory(user_id: int):
    for row in sheet_memory.get_all_records():
        if str(row.get("id")) == str(user_id):
            return row
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

async def set_reminder(chat_id: int, text: str, dt: datetime):
    delay = (dt - datetime.now(TZ)).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
        await bot.send_message(chat_id, f"\u23f0 Напоминание: {text}")

def parse_datetime(text):
    text = text.lower().strip()
    now = datetime.now(TZ)
    for word, delta in [("сегодня", 0), ("завтра", 1), ("послезавтра", 2)]:
        if word in text:
            m = re.search(r"(\d{1,2})[:.](\d{2})", text)
            if m:
                h, m = m.groups()
                return TZ.localize(datetime.combine(now.date() + timedelta(days=delta), datetime.strptime(f"{h}:{m}", "%H:%M").time()))
    m = re.match(r"(\d{2})\.(\d{2})(?:\.(\d{2,4}))?\s*(\d{1,2})[:.](\d{2})", text)
    if m:
        day, mon, y, h, mi = m.groups()
        y = int(y) if y else now.year
        if y < 100: y += 2000
        try:
            return TZ.localize(datetime(y, int(mon), int(day), int(h), int(mi)))
        except: return None

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    text = (
        "\U0001F44B Привет!\n"
        "Я Элиан — Telegram-ассистентка, которая умеет продавать и удивлять \U0001F60C\n"
        "Хочешь такого же бота, который работает 24/7 и приносит заявки каждый день?\n\n"
        "Вот 3 живых примера, которые уже приносят заявки:\n\n"
        "\U0001F6CB @SofaMasterBot — студия по продаже диванов\n"
        "\U0001F698 @DetailingShowroomBot — детейлинг-студия\n"
        "\U0001F380 @SmartCloser15Bot — я сама, презентационный бот\n\n"
        "\U0001F4CC Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001F4DD Оставить заявку", callback_data="start_form")]
    ])
    photo = FSInputFile("images/photo2.jpg")
    await msg.answer_photo(photo, caption=text, reply_markup=buttons)

@router.callback_query(F.data == "start_form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@router.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "id", msg.from_user.id)
    save_memory(msg.from_user.id, "name", msg.text)
    save_chat_message(msg.from_user.id, msg.text, msg.text)
    await state.update_data(name=msg.text)
    await msg.answer("Сфера или ниша? (например: студия, СТО, клиника)")
    await state.set_state(Form.niche)

@router.message()
async def free_chat(msg: Message):
    mem = get_memory(msg.from_user.id)
    name = mem.get("name", "—")
    summary = f"\n\nКонтекст: Имя {name}, ниша {mem.get('niche','')}, цель {mem.get('goal','')}, трафик {mem.get('traffic','')}, бюджет {mem.get('budget','')}"
    prompt = [
        {"role": "system", "content": "Ты Telegram-ассистентка по имени Элиан. Общайся тепло, уверенно, с юмором и пользой. Ты элитный помощник." + summary},
        {"role": "user", "content": msg.text}
    ]
    try:
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.75)
        reply = r.choices[0].message.content
    except:
        reply = "⚠️ Ошибка. Попробуйте позже."
    save_chat_message(msg.from_user.id, name, msg.text)
    await msg.answer(reply)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
