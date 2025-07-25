# ✅ ФУЛЛ-КОД ОБНОВЛЁННОГО БОТА "ЭЛИАН" С УМНОЙ ПАМЯТЬЮ, АНАЛИЗОМ И ПОДБОРКОЙ ПАКЕТОВ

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
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])

def save_memory(user_id: int, field: str, value: str):
    headers = sheet_memory.row_values(1)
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
    values = [new_row.get(h, "") for h in headers]
    sheet_memory.append_row(values)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "interests": r"(хочу|интересует|нужно|мечтаю|надо).{0,30}(заявки|рост|клиенты|автоматизац|чат|бот)",
        "style": r"(дружелюбно|официально|по-своему|честно|вежливо)",
        "pain": r"(устал|надоело|забываю|нет времени|теряю заявки)",
        "goal": r"(цель|хочу|ищу).{0,20}(бот|ассистент|инструмент)"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я — Элиан, Telegram-ассистентка. Вместо 'бота' — я твой отдел продаж.\n"
        "Отвечаю, собираю заявки, напоминаю и веду всё в таблице.\n\n"
        "Вот боты, которые уже работают:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎓 @santafe2025_bot\n\n"
        "📌 Базовый — 10К • Стандарт — 45К • Премиум — 75К\n"
        "Каждый умеет больше. Но даже простой — экономит 40+ часов в месяц.\n"
        "Нажми кнопку и расскажи немного о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.message()
async def smart_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    user_id = msg.from_user.id
    context = next((row for row in memory if str(row.get("id")) == str(user_id)), {})
    intro = f"Имя: {context.get('name','')}, Ниша: {context.get('niche','')}, Цель: {context.get('goal','')}"

    prompt = [
        {"role": "system", "content": (
            f"Ты — умная Telegram-ассистентка Элиан. Говоришь уверенно, дружелюбно, вдохновляюще."
            f"флиртуешь, но умеренно. У тебя есть данные: {intro}.\n"
            f"Ты умеешь советовать подходящий тариф (30К / 45К / 75К) в зависимости от бюджета, целей, задач."
        )},
        {"role": "user", "content": msg.text}
    ]

    try:
        response = openai.chat.completions.create(
            model="gpt-4",
            messages=prompt,
            temperature=0.8
        )
        reply = response.choices[0].message.content
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(user_id, k, v)
        await msg.answer(reply)
    except Exception as e:
        print("OpenAI Error:", e)
        await msg.answer("⚠️ Ошибка ответа. Я уже чиню!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
