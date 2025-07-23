import os, json, asyncio, re
from datetime import datetime, timedelta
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

async def set_reminder(chat_id: int, text: str, dt: datetime):
    delay = (dt - datetime.now(TZ)).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
        await bot.send_message(chat_id, f"⏰ Напоминание: {text}")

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

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    text = (
        "👋 Привет!\n"
        "Я Элиан — Telegram-ассистентка, которая умеет продавать и удивлять 😌\n"
        "Хочешь такого же бота, который работает 24/7 и приносит заявки каждый день?\n\n"
        "Вот 3 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="start_form")]
    ])
    await msg.answer(text, reply_markup=buttons)

@router.callback_query(F.data == "start_form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут?")
    await state.set_state(Form.name)
    await callback.answer()

@router.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "id", msg.from_user.id)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.update_data(name=msg.text)
    await msg.answer("Сфера или ниша? (например: студия, СТО, клиника)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def step_niche(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.update_data(niche=msg.text)
    await msg.answer("Что хотите автоматизировать или упростить?")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def step_goal(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.update_data(goal=msg.text)
    await msg.answer("Уже есть клиенты / поток?")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def step_traffic(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.update_data(traffic=msg.text)
    await msg.answer("Какой бюджет на запуск?")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def step_budget(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.update_data(budget=msg.text)
    await msg.answer("Что важно: продажи, автоматизация, доверие?")
    await state.set_state(Form.need)

@router.message(Form.need)
async def step_need(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "need", msg.text)
    await state.update_data(need=msg.text)
    await msg.answer("Есть сайт, портфолио или примеры работ?")
    await state.set_state(Form.portfolio)

@router.message(Form.portfolio)
async def step_portfolio(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "portfolio", msg.text)
    await state.update_data(portfolio=msg.text)
    await msg.answer("Хобби, стиль, что вам близко по духу?")
    await state.set_state(Form.interests)

@router.message(Form.interests)
async def step_interests(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "interests", msg.text)
    await state.update_data(interests=msg.text)
    await msg.answer("Телеграм или телефон для связи?")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def step_contact(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "contact", msg.text)
    await state.update_data(contact=msg.text)
    await msg.answer("Готовы стартовать на днях или позже?")
    await state.set_state(Form.start_ready)

@router.message(Form.start_ready)
async def step_start_ready(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "start_ready", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ)
    sheet_app.append_row([
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("need"),
        data.get("portfolio"), data.get("interests"), data.get("contact"),
        data.get("start_ready"), now.strftime("%Y-%m-%d %H:%M")
    ])
    await bot.send_message(OWNER_ID, f"🌸 Новая заявка от {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nБюджет: {data.get('budget')}\nКонтакт: {data.get('contact')}")
    await msg.answer("✅ Спасибо! Ваша заявка сохранена. Я всё передала — с вами скоро свяжутся 💌")
    asyncio.create_task(set_reminder(msg.chat.id, "связь по заявке", now + timedelta(hours=3)))
    await state.clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
