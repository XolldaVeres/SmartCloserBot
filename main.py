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
from os import listdir
from os.path import isfile, join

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
sheet_app = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Заявки")
sheet_memory = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Память")
sheet_schedule = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Расписание")
sheet_chat = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Чат")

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
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

def get_today_count():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    rec = sheet_app.get_all_records()
    return sum(1 for r in rec if r.get("timestamp", "").startswith(today))

def schedule_followup(user_id: int, contact: str):
    now = datetime.now(TZ)
    for days in [1, 3]:
        dt = (now + timedelta(days=days)).strftime("%Y-%m-%d")
        sheet_schedule.append_row([dt, user_id, contact, f"followup_{days}"])

@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer(
        "💰 <b>Тарифы на готовых ассистентов</b> 🧠🤖\n\n"
        "🛋 <b>@SofaMasterBot</b> — продажи диванов\n"
        "🚘 <b>@DetailingShowroomBot</b> — авто-детейлинг\n"
        "🎀 <b>@SmartCloser15Bot</b> — презентационный бот\n\n"
        "📌 Возможности:\n"
        "• Общается вместо тебя 24/7 🕒\n"
        "• Ведёт расписание, исключает пересечения 📆\n"
        "• Принимает заявки и напоминает клиентам ✍️🔔\n"
        "• Отвечает на вопросы как человек 💬\n\n"
        "<b>Тарифы:</b>\n"
        "⭐ <b>STARTER — 30 000 ₽</b>\n• Приём заявок, AI-ответы, Таблица\n\n"
        "🚀 <b>BUSINESS — 45 000 ₽</b>\n• + расписание, напоминания, адаптация\n\n"
        "👑 <b>ULTIMATE — 75 000 ₽</b>\n• + админка, CRM, доработки\n\n"
        "🔥 Скидка первым клиентам до 75 000 ₽!\n"
        "📩 Просто нажми «Оставить заявку» ниже 👇"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    try:
        files = sorted([
            f for f in listdir("images/reviews")
            if isfile(join("images/reviews", f)) and f.lower().endswith((".jpg", ".jpeg", ".png"))
        ])
        album = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{name}")) for name in files]
        if album:
            await callback.message.answer("🧾 Вот реальные отзывы клиентов ❤️")
            await callback.message.answer_media_group(media=album)
        else:
            await callback.message.answer("Папка с отзывами пуста. Добавь картинки в images/reviews/ 🗂")
    except Exception as e:
        print("Ошибка отзывов:", e)
        await callback.message.answer("⚠️ Отзывы пока не загрузились.")
    await callback.answer()

@router.message()
async def free_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    context = next((row for row in memory if str(row.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    info = f"Имя: {name}, Ниша: {context.get('niche')}, Цель: {context.get('goal')}, Трафик: {context.get('traffic')}, Бюджет: {context.get('budget')}"

    prompt = [
        {"role": "system", "content": (
            "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная, игривая и заботливая девушка, "
            "которая ведёт клиента легко, тепло и с юмором. Ты не говоришь как бот, ты флиртуешь в меру и создаёшь настроение ✨. "
            f"У тебя уже есть информация: {info}"
        )},
        {"role": "user", "content": msg.text}
    ]

    try:
        openai_response = openai.chat.completions.create(
            model="gpt-4",
            messages=prompt,
            temperature=0.88
        )
        reply = openai_response.choices[0].message.content
        sheet_chat.append_row([
            datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
            name, str(msg.from_user.id), msg.text
        ])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        await msg.answer("⚠️ Ой, я заглючила на секунду — уже всё чиню 🙈")
        print("chat error:", e)

async def followup_checker():
    while True:
        now = datetime.now(TZ).strftime("%Y-%m-%d")
        recs = sheet_schedule.get_all_records()
        for r in recs:
            if r.get("date") == now:
                user_id = r.get("user_id")
                contact = r.get("contact")
                reason = r.get("reason")
                try:
                    text = "✨ Приветик! Просто хотела напомнить, что я всё ещё с тобой и готова помочь — не теряйся 💌" if reason == "followup_1" else "⏰ Элиан напоминает: ты мне нужен 💕 Если ещё актуально — я на связи ✨"
                    await bot.send_message(user_id, text)
                except Exception as e:
                    print("followup error:", e)
        await asyncio.sleep(3600 * 6)

async def main():
    asyncio.create_task(followup_checker())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
