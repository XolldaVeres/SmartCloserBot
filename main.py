import os, json, asyncio, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto, InputMedia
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
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "👋 Привет!\n\n"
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
        "💸 Цены — прозрачные и адекватные:\n"
        "<b>1. Базовый</b> — 10 000 ₽\n• приём заявок\n• AI-ответы\n• таблица для заявок\n\n"
        "<b>2. Стандарт</b> — 45 000 ₽\n• + расписание с занятыми слотами\n• + напоминания\n• + адаптация под нишу\n\n"
        "<b>3. Премиум</b> — 75 000 ₽\n• всё выше + автоматизация + админ-панель\n• + лояльность и поддержка\n• + можно подключить оплату, CRM и кастомный ИИ\n\n"
        "💥 <b>Первым 3 клиентам — скидка до 75 000 ₽ (вместо 150 000)</b>\n"
        "Приведи клиента — получи до 5 000 ₽\nЕсли оставим рекламу бота внутри — ещё -3 000 ₽\n\n"
        "🧠 Хочешь такой же под себя?\nПиши — подберём лучший вариант под твой бизнес."
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут, герой? (например, Алексей)")
    await callback.answer()

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 А чем ты занимаешься? (например: делаю сайты, коучу людей, чиню брови)")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что бы ты хотел доверить мне? (например: заявки, расписание, чат)")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где ты ловишь клиентов? (инстаграм, сарафан, сайт?)")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой бюджет примерно планируешь? (30к, до 50к, по любви?)")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Оставь контакт — @юзернейм, телефон или почта, куда писать 💌")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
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
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь. Ты супер 😎")
    await state.clear()

@router.callback_query(F.data == "services")
async def service_offer(callback: CallbackQuery):
    memory = get_memory(callback.from_user.id)
    budget = memory.get("budget", "")
    price_note = "Вот что могу предложить:"
    if budget:
        try:
            num = int(re.search(r'\d+', budget.replace(" ", "")).group())
            if num <= 30000:
                price_note = "📌 По бюджету могу предложить <b>Базовый</b> или индивидуальный пакет:"
        except:
            pass
    await callback.message.answer(price_note + "\n\n"
        "<b>1. Базовый</b> — 10 000 ₽\n• заявки, AI, таблица\n\n"
        "<b>2. Стандарт</b> — 45 000 ₽\n• + расписание и напоминания\n\n"
        "<b>3. Премиум</b> — 75 000 ₽\n• + админ-панель и кастомизация\n", reply_markup=main_keyboard)
    await callback.answer()

@router.callback_query(F.data == "use_cases")
async def cb_use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где применяется бот:\n\n"
        "• автоуслуги, детейлинг, шиномонтаж\n"
        "• салоны красоты и мастера\n"
        "• репетиторы, онлайн-школы\n"
        "• продажа мебели, авто, техники\n"
        "• юристы, клиники, СТО и др.\n\n"
        "Главное — у тебя есть клиент, а бот берёт на себя рутину"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def cb_reviews(callback: CallbackQuery):
    folder = "images/reviews"
    photos = [f"{folder}/{f}" for f in os.listdir(folder) if f.endswith(('.jpg', '.png'))]
    media = [InputMediaPhoto(media=FSInputFile(photo)) for photo in photos]
    if media:
        await callback.message.answer_media_group(media)
    else:
        await callback.message.answer("🧐 Пока отзывов нет — скоро будут!")
    await callback.answer()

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

def get_memory(user_id: int):
    for row in sheet_memory.get_all_records():
        if str(row.get("id")) == str(user_id):
            return row
    return {}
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
    memory = get_memory(msg.from_user.id)
    name = memory.get("name", "")
    info = (
        f"Имя: {name}, "
        f"Ниша: {memory.get('niche', '')}, "
        f"Цель: {memory.get('goal', '')}, "
        f"Трафик: {memory.get('traffic', '')}, "
        f"Бюджет: {memory.get('budget', '')}"
    )
    prompt = [
        {"role": "system", "content": (
            "Ты — Telegram-ассистентка по имени Элеан. Общайся как умная, уверенная, игривая и заботливая девушка, "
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
            name, str(msg.from_user.id), msg.text, reply
        ])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        print("GPT Error:", e)
        await msg.answer("⚠️ Ой, я заглючила на секунду — уже всё чиню 🙈")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
