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
sheet_schedule = sheet.worksheet("Расписание")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку 💪", callback_data="form")],
    [InlineKeyboardButton(text="Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="Отзывы", callback_data="reviews")],
    [InlineKeyboardButton(text="Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="Где применяется", callback_data="cases")]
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
        field_index = headers.index(field) + 1
        records = sheet_memory.get_all_records()
        for idx, row in enumerate(records, start=2):
            if str(row.get("id")) == str(user_id):
                sheet_memory.update_cell(idx, field_index, value)
                return
        new_row = {h: "" for h in headers}
        new_row["id"] = user_id
        new_row[field] = value
        sheet_memory.append_row([new_row.get(h, "") for h in headers])
    except Exception as e:
        print("save_memory error:", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except:
        return {}
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])
@router.message()
async def handle_chat(msg: Message):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
        prompt = [
            {"role": "system", "content": "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная девушка, не повторяйся, не здороваешься дважды. Используй данные: " + context},
            {"role": "user", "content": msg.text}
        ]
        save_chat_message(msg.from_user.id, name, msg.text)
        response = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.7)
        await msg.answer(response.choices[0].message.content)
    except Exception as e:
        await msg.answer("⚠️ Ошибка. Попробуй позже.")
        print("chat error:", e)

@router.callback_query(F.data == "faq")
async def faq_handler(call: CallbackQuery):
    await call.message.answer("💬 Есть вопросы? Задавай прямо здесь — я на связи 24/7!")

@router.callback_query(F.data == "services")
async def services_handler(call: CallbackQuery):
    await call.message.answer(
        "<b>Тарифы:</b>\n\n"
        "🔥 STARTER — 30 000 ₽\n• Заявки\n• AI-ответы\n• Таблица\n\n"
        "🚀 BUSINESS — 45 000 ₽\n• Всё из Starter\n• Расписание + напоминания\n• Под нишу\n\n"
        "👑 ULTIMATE — 75 000 ₽\n• Всё из Business\n• Админка, CRM, Оплаты\n• Кастом AI, поддержка\n\n"
        "🔥 Первым 3 — от 10-20к по договорённости\n"
        "Пиши @CVmorion"
    )

@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    await call.message.answer("📍Подходит для: мастеров, клиник, студий, репетиторов, авто и др.")

@router.callback_query(F.data == "reviews")
async def reviews_handler(call: CallbackQuery):
    for i in range(1, 7):
        photo = FSInputFile(f"images/reviews/photo{i}.jpg")
        await call.message.answer_photo(photo)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
