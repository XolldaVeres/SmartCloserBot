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
    day = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])

caption = (
    "💎 Привет, солнце 🌞\n\n"
    "Я — Telegram-ассистентка Элиан. Помогаю бизнесам автоматизировать продажи, запись, и общение.\n\n"
    "Мои коллеги уже приносят заявки:\n"
    "🛋 @SofaMasterBot\n"
    "🚘 @DetailingShowroomBot\n"
    "🎀 @SmartCloser15Bot\n"
    "🎓 @santafe2025_bot\n\n"
    "Все боты:\n"
    "• ведут клиентов и сохраняют диалог\n"
    "• сами записывают и напоминают\n"
    "• показывают расписание\n"
    "• запоминают, анализируют, советуют\n\n"
    "Нужен такой? Нажми кнопку и оставь заявку ✍️"
)

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)
@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут?")
    await callback.answer()

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 Чем ты занимаешься? Расскажи коротко")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что ты хочешь автоматизировать? Или как хочешь, чтобы я помогла?")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где ты ловишь клиентов: Инста, сарафан, реклама?")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 На какой бюджет ориентируемся?")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Как с тобой связаться — @юзернейм или номер?")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

    # Проверка на занятость
    records = sheet_schedule.get_all_values()[1:]
    day_today = now.split(" ")[0]
    today_count = sum(1 for r in records if r and r[0] == day_today)
    if today_count >= 3:
        await msg.answer("🕒 Сегодня уже плотно — давай подберём другой день, когда будет посвободнее?")
    else:
        sheet_schedule.append_row([day_today, now.split(" ")[1], "Презентация", data.get("name"), data.get("contact")])

    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("contact")
    ])

    await bot.send_message(
        OWNER_ID,
        f"📩 Новая заявка\n\nИмя: {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nТрафик: {data.get('traffic')}\nБюджет: {data.get('budget')}\nКонтакт: {data.get('contact')}\nВремя: {now}"
    )
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь 😎")
    await state.clear()
@router.message()
async def free_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    context = next((row for row in memory if str(row.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    info = f"Имя: {name}, Ниша: {context.get('niche')}, Цель: {context.get('goal')}, Трафик: {context.get('traffic')}, Бюджет: {context.get('budget')}"

    prompt = [
        {"role": "system", "content": (
            "Ты — Telegram-ассистентка по имени Элиан. Умная, уверенная, вдохновляющая. Не повторяйся, говори естественно, вникай в бизнес. "
            "Спрашивай в диалоге: какой объём заявок, как сейчас работает, как долго ищет решение, важна ли поддержка, бюджет гибкий или нет. "
            f"Вот что уже известно: {info}"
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
        await msg.answer("⚠️ Ошибка. Уже чиню 🙈")
        print("chat error:", e)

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
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result
@router.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery):
    await callback.message.answer(
        "👋 <b>Привет!</b>\n"
        "Если тебе нужен Telegram-бот, который <b>реально работает</b> и <b>сам собирает клиентов</b> — вот 4 примера:\n\n"
        "🛋 <b>@SofaMasterBot</b>\n"
        "🚘 <b>@DetailingShowroomBot</b>\n"
        "🎀 <b>@SmartCloser15Bot</b>\n"
        "🎓 <b>@santafe2025_bot</b>\n\n"
        "Они:\n"
        "✅ принимают заявки 24/7\n"
        "✅ не допускают пересечений по времени\n"
        "✅ напоминают клиенту\n"
        "✅ ведут расписание и память\n"
        "✅ отвечают на любые вопросы — AI внутри\n\n"
        "📌 <i>Решают всё без участия человека</i>\n\n"
        "💸 <b>Тарифы:</b>\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n• Заявки\n• AI\n• Таблицы\n\n"
        "🚀 <b>BUSINESS — 45 000 ₽</b>\n• + Расписание\n• + Напоминания\n• + Адаптация\n\n"
        "👑 <b>ULTIMATE — 75 000 ₽</b>\n• + Админ-панель\n• + Оплата, CRM, кастомный AI\n• + Поддержка и автоматизация\n\n"
        "🎁 <b>Акции:</b> –3 000 ₽ за каждого клиента (до –30 000 ₽)\n"
        "📌 <i>Можно и по договорённости. Всё обсуждаемо.</i>"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def show_reviews(callback: CallbackQuery):
    photos = []
    for i in range(1, 4):
        path = f"images/reviews/phot{i}.jpg"
        if os.path.exists(path):
            photos.append(FSInputFile(path))
    if photos:
        for photo in photos:
            await callback.message.answer_photo(photo)
    await callback.message.answer("📢 Отзывы и скрины — живые и реальные. Клиенты довольны, боты работают 💪")
    await callback.answer()

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 <b>Где применим бот:</b>\n"
        "• Репетиторы\n• Мастера ногтевого сервиса\n• Парикмахеры\n• СТО\n• Клиники\n"
        "• Детские центры\n• Онлайн-школы\n• Тренеры\n• Психологи\n• Фотографы\n"
        "• Автосалоны\n• Фитнес-клубы\n• Коворкинги\n• Турфирмы\n• Дизайнеры\n"
        "• Продюсеры\n• Юристы\n• Курсы\n• Маркетологи\n• Строители\n"
        "…и ещё десятки сфер. Бот адаптируется под любую задачу 🙌"
    )
    await callback.answer()
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
