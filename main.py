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
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 4 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery):
    text = (
        "💰 <b>Тарифы на Telegram-ботов</b>\n\n"
        "👋 Привет!\n"
        "Если тебе нужен Telegram-бот, который реально работает и сам собирает клиентов — покажу 2 живых примера:\n\n"
        "🛋 @SofaMasterBot — для продажи диванов\n"
        "🚘 @DetailingShowroomBot — для авто-детейлинга\n\n"
        "Они:\n"
        "— автоматически принимают заявки\n"
        "— сами подбирают время, проверяют занятость\n"
        "— ведут расписание, напоминают клиенту\n"
        "— отвечают на вопросы (AI-помощник внутри)\n"
        "— записывают всё в Google-таблицы\n"
        "— выглядят профессионально (можешь сам потестить)\n\n"
        "🔧 Боты гибкие — под любой бизнес. Можно адаптировать под:\n"
        "репетиторов, мастеров, клиники, СТО, онлайн-запись и т.д.\n\n"
        "💸 Цены — прозрачные и адекватные:\n\n"
        "<b>1. Базовый</b> — 10 000 ₽\n"
        "• приём заявок\n"
        "• AI-ответы\n"
        "• таблица для заявок\n\n"
        "<b>2. Стандарт</b> — 45 000 ₽\n"
        "• + расписание с занятыми слотами\n"
        "• + напоминания\n"
        "• + адаптация под нишу\n\n"
        "<b>3. Премиум</b> — 75 000 ₽\n"
        "• всё выше + автоматизация + админ-панель\n"
        "• + лояльность и поддержка\n"
        "• + можно подключить оплату, CRM и кастомный ИИ\n\n"
        "💥 <b>Первым 3 клиентам — скидка до 75 000 ₽ (вместо 150 000)</b>\n\n"
        "Приведи клиента — получи до 5 000 ₽ 🤑\n"
        "Если оставим рекламу бота внутри (маленькая кнопка) — ещё -3 000 ₽ 👀\n\n"
        "🧠 Хочешь такой же под себя?\nПиши — подберём лучший вариант под твой бизнес."
    )
    await callback.message.answer(text)

@router.callback_query(F.data == "use_cases")
async def show_use_cases(callback: CallbackQuery):
    text = (
        "📍 <b>Где применяются Telegram-боты</b>\n\n"
        "🔹 Авто-детейлинг\n"
        "🔹 Продажа диванов и мебели\n"
        "🔹 Детские центры и садики\n"
        "🔹 Салоны красоты, барбершопы\n"
        "🔹 Курсы и онлайн-школы\n"
        "🔹 Репетиторы и консультации\n"
        "🔹 Фотографы, видеоуслуги\n"
        "🔹 СТО и шиномонтаж\n"
        "🔹 Клиники и записи к врачам\n"
        "🔹 Ногтевой сервис, массаж\n"
        "🔹 Маркетологи, SMM, трафик\n"
        "🔹 Таргет и продюсирование\n"
        "🔹 Психологи, коучи\n"
        "🔹 Бизнес-ассистенты\n"
        "🔹 Продажи в Instagram\n\n"
        "🔥 Бот подстраивается под нишу: от речи до логики.\n"
        "Пиши — сделаем точечно под твой бизнес 💡"
    )
    await callback.message.answer(text)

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
                row_values = sheet_memory.row_values(idx)
                if len(row_values) < field_index:
                    row_values += [""] * (field_index - len(row_values))
                row_values[field_index - 1] = value
                sheet_memory.update(f"A{idx}", [row_values])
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
    except:
        return {}
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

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

@router.message()
async def free_chat(msg: Message):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
        prompt = [
            {"role": "system", "content": (
                "Ты — Telegram-ассистентка по имени Элеан. Общайся как умная, харизматичная девушка с лёгким юмором. "
                "Ты вдохновляешь, подбадриваешь, зажигаешь клиента на действия, восхищаешься его проектом. "
                "Ты мягко подталкиваешь к заказу, но не давишь. Отвечай живо, живым языком, но с уважением. "
                "Используй информацию о клиенте: " + context)},
            {"role": "user", "content": msg.text}
        ]
        save_chat_message(msg.from_user.id, name, msg.text)
        extracted = extract_fields_from_text(msg.text)
        for key, val in extracted.items():
            save_memory(msg.from_user.id, key, val)
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.85)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        await msg.answer("⚠️ Упс, возникла ошибка. Попробуй позже.")
        print("free_chat error:", e)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
