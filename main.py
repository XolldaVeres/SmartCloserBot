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

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="📌 Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="offer")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact"]
            sheet_memory.append_row(headers)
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
    except Exception as e:
        print("save_memory error:", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        print("get_memory error:", e)
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    try:
        sheet_chat.append_row([now, name, str(user_id), text])
    except Exception as e:
        print("save_chat_message error:", e)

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

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов:\n\n"
        "🛋 @SofaMasterBot\n"
        "🚘 @DetailingShowroomBot\n"
        "🎀 @SmartCloser15Bot\n"
        "🎓 @santafe2025_bot\n\n"
        "📌 Все они сами:\n• ведут клиентов\n• напоминают\n• продают\n• отвечают на вопросы\n\n"
        "Хочешь такого же? Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "offer")
async def send_offer(call: CallbackQuery):
    text = (
        "👋 Привет!\n\n"
        "Если хочешь Telegram-бота, который работает — вот примеры:\n"
        "🛋 @SofaMasterBot\n"
        "🚘 @DetailingShowroomBot\n"
        "🎀 @SmartCloser15Bot\n\n"
        "📌 Все они:\n"
        "✅ Принимают заявки 24/7\n"
        "✅ Расписание + напоминания\n"
        "✅ Встроенный AI, CRM, отчёты\n\n"
        "🎯 Пакеты:\n\n"
        "🔥 STARTER — 30 000 ₽\n• Заявки + AI-ответы\n\n"
        "🚀 BUSINESS — 45 000 ₽\n• Всё из STARTER + расписание\n\n"
        "👑 ULTIMATE — 75 000 ₽\n• Всё из BUSINESS + оплата, CRM, панель\n\n"
        "⚠️ Сейчас акция: от 150 000 ₽ → от 30 000 ₽\n"
        "🎁 Бонусы: –5000 ₽ за друга, –3000 ₽ за наш тег\n"
        "Пиши 👉 @CVmorion"
    )
    await call.message.answer(text)
    await call.answer()

@router.message()
async def free_chat(msg: Message):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
        save_chat_message(msg.from_user.id, name, msg.text)
        extracted = extract_fields_from_text(msg.text)
        for key, val in extracted.items():
            save_memory(msg.from_user.id, key, val)

        trigger_words = ["цена", "стоимость", "пакет", "тариф", "бот готовый", "продажа"]
        if any(word in msg.text.lower() for word in trigger_words):
            await msg.answer("Если интересно, расскажу про тарифы 💰 — или нажми кнопку ниже!")

        prompt = [
            {"role": "system", "content": "Ты — Telegram-ассистентка Элиан. Общайся как умная, уверенная девушка с лёгким юмором. Не говори 'я рад/рада' и 'должен/должна'. Помогай и подталкивай к заказу Telegram-бота. Вот данные о человеке: " + context},
            {"role": "user", "content": msg.text}
        ]
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.8)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        print("free_chat error:", e)
        await msg.answer("⚠️ Упс, что-то пошло не так. Попробуй позже, хорошо?")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
