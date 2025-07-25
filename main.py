# main.py (1/2)
import os, json, asyncio, re
from datetime import datetime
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
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])
def save_memory(user_id: int, field: str, value: str):
    headers = sheet_memory.row_values(1)
    if field not in headers:
        headers.append(field)
        sheet_memory.update(range_name="A1", values=[headers])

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
        "🔹 Привет, солнце 🌞\n\n"
        "Я — твой AI-продажник. Работаю 24/7, веду заявки, продаю, запоминаю, не болею 😇\n\n"
        "Вот примеры, где мои сёстры уже приносят клиентов:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n🎓 @santafe2025_bot\n\n"
        "📌 Хочешь такую же — расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут?")
    await callback.answer()

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 Чем ты занимаешься?")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что бы ты хотел доверить мне?")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где ты находишь клиентов?")

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой бюджет на бота планируешь?")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Оставь контакт — @юзернейм, номер или почта")

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("contact")
    ])
    await bot.send_message(
        OWNER_ID,
        f"📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🏷 Ниша: {data.get('niche')}\n"
        f"🎯 Цель: {data.get('goal')}\n"
        f"🚀 Трафик: {data.get('traffic')}\n"
        f"💰 Бюджет: {data.get('budget')}\n"
        f"📞 Контакт: {data.get('contact')}\n"
        f"🕒 Время: {now}"
    )
    await msg.answer("✨ Готово! Заявка записана — свяжусь с тобой 💌")
    await state.clear()

@router.callback_query(F.data == "feedback")
async def feedback(callback: CallbackQuery):
    review_dir = "images/reviews/"
    review_files = sorted([f for f in listdir(review_dir) if isfile(join(review_dir, f)) and f.endswith(".jpg")])
    if not review_files:
        await callback.message.answer("Отзывов пока нет 😢")
        return
    media = [InputMediaPhoto(FSInputFile(join(review_dir, f))) for f in review_files]
    await callback.message.answer_media_group(media)

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    user_id = callback.from_user.id
    memory = sheet_memory.get_all_records()
    budget = ""
    for row in memory:
        if str(row.get("id")) == str(user_id):
            budget = row.get("budget", "")
            break

    suggestion = ""
    try:
        value = int(re.sub(r"[^\d]", "", budget))
        if value < 30000:
            suggestion = "\n👉 Тебе подойдёт <b>Базовый</b> или <b>По договорённости</b>"
        elif value < 50000:
            suggestion = "\n👉 Рассмотри <b>Стандарт</b> — там уже расписание и AI"
        else:
            suggestion = "\n👉 Тебе будет полезен <b>Премиум</b> — всё под ключ"
    except:
        pass

    await callback.message.answer(
        "<b>💸 Тарифы:</b>\n\n"
        "<b>1. Базовый — 10 000 ₽</b>\n• заявки\n• AI-ответы\n• таблица заявок\n\n"
        "<b>2. Стандарт — 45 000 ₽</b>\n• всё выше\n• расписание\n• напоминания\n• адаптация\n\n"
        "<b>3. Премиум — 75 000 ₽</b>\n• всё выше\n• автоматизация\n• оплата и CRM\n• поддержка\n\n"
        "🛠 По договорённости — для проектов от 5 000 ₽ до 200 000 ₽" + suggestion,
        parse_mode="HTML"
    )

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где работают мои клоны:\n\n"
        "• студии мебели и диванов 🛋\n"
        "• авто-детейлинг и СТО 🚗\n"
        "• стоматологии и клиники 🦷\n"
        "• онлайн-школы и коучи 🎓\n"
        "• салоны красоты 💅\n"
        "• астрологи, психологи 🔮\n"
        "• фотографы, курсы, марафоны\n"
        "• и ещё 50+ ниш 🔥"
    )

@router.message()
async def free_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    context = next((row for row in memory if str(row.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    info = ", ".join(f"{k}: {v}" for k, v in context.items() if v and k != "id")

    prompt = [
        {"role": "system", "content": (
            f"Ты — Элеан, AI-девушка. Уверенная, умная, флиртующая в меру. "
            f"Ты продаёшь Telegram-ботов и общаешься с теплом, легко, по-человечески.\n"
            f"Контекст клиента: {info}"
        )},
        {"role": "user", "content": msg.text}
    ]

    try:
        response = openai.chat.completions.create(
            model="gpt-4o",
            messages=prompt,
            temperature=0.7
        )
        reply = response.choices[0].message.content.strip()
        sheet_chat.append_row([
            datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
            name, str(msg.from_user.id), msg.text
        ])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        await msg.answer("⚠️ Я на секунду подвисла, но уже оживаю ✨")
        print(e)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
