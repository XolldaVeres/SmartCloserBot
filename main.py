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

def save_memory(user_id, field, value):
    headers = sheet_memory.row_values(1)
    if field not in headers:
        headers.append(field)
        sheet_memory.update("A1", [headers])
    idx = headers.index(field) + 1
    rows = sheet_memory.get_all_records()
    for ridx, row in enumerate(rows, start=2):
        if str(row.get("id")) == str(user_id):
            sheet_memory.update_cell(ridx, idx, value)
            return
    new = [""] * len(headers)
    new[headers.index("id")] = str(user_id)
    new[idx - 1] = value
    sheet_memory.append_row(new)

def extract_fields_from_text(text: str):
    result = {}
    patterns = {
        "name": r"меня зовут\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(занимаюсь|я из|у меня)\s+([\w\s\-]+)",
        "goal": r"(хочу|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|трафик)",
        "budget": r"(до|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|(?:\+7\d{10})|(?:\d{10})|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for k, p in patterns.items():
        m = re.search(p, text, re.IGNORECASE)
        if m:
            result[k] = m.group(0).strip()
    return result

def get_today_count():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    recs = sheet_app.get_all_records()
    return sum(1 for r in recs if r.get("timestamp", "").startswith(today))

def schedule_followup(user_id, contact):
    now = datetime.now(TZ)
    for key, delta in [("followup_1", timedelta(days=1)), ("followup_2", timedelta(days=3))]:
        dt = (now + delta).strftime("%Y-%m-%d")
        sheet_schedule.append_row([dt, user_id, contact, key])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7.\n"
        "Получаешь заявки, ведёшь память, отвечаешь — всё как человек.\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    if get_today_count() >= 3:
        await callback.message.answer("📅 Сегодня лимит заявок исчерпан. Попробуем завтра?")
        await callback.answer()
        return
    await state.set_state(Form.name)
    await callback.message.answer("😉 Как тебя зовут? Например: Алексей")
    await callback.answer()

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 Чем занимаешься? Например: делаю сайты, клининговые услуги")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что мне доверишь? Например: заявки, расписание, чат")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где привлекаешь клиентов? (инста, сайт, сарафан?)")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Бюджет? Например: до 50к, по любви")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Контакт — @ник, телефон или почта")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y‑%m‑%d %H:%M")
    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("contact")
    ])
    schedule_followup(msg.from_user.id, data.get("contact"))
    await bot.send_message(
        OWNER_ID,
        f"📩 <b>Новая заявка</b>\n\n"
        f"Имя: {data.get('name')}\n"
        f"Ниша: {data.get('niche')}\n"
        f"Цель: {data.get('goal')}\n"
        f"Трафик: {data.get('traffic')}\n"
        f"Бюджет: {data.get('budget')}\n"
        f"Контакт: {data.get('contact')}\n"
        f"Время: {now}"
    )
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь. Ты супер 😎")
    await state.clear()

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где уже работают мои клоны:\n• мебель, авто, клиники, салоны бровей и многое другое…"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback(callback: CallbackQuery):
    try:
        files = sorted([
            f for f in listdir("images/reviews")
            if isfile(join("images/reviews", f)) and f.lower().endswith((".jpg", ".jpeg", ".png"))
        ])
        if files:
            await callback.message.answer("🧾 Вот реальные отзывы клиентов:")
            media = [InputMediaPhoto(FSInputFile(f"images/reviews/{n}")) for n in files]
            await callback.message.answer_media_group(media=media)
        else:
            await callback.message.answer("Папка с отзывами пуста.")
    except Exception:
        await callback.message.answer("⚠️ Ошибка загрузки отзывов.")
    await callback.answer()

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💰 Тарифы на готовых ассистентов:\n"
        "⭐ STARTER – 30 000 ₽\n"
        "🚀 BUSINESS – 45 000 ₽\n"
        "👑 ULTIMATE – 75 000 ₽\n"
        "Скидка первым клиентам!"
    )
    await callback.answer()

@router.message()
async def free_chat(msg: Message):
    ctxs = sheet_memory.get_all_records()
    ctx = next((r for r in ctxs if str(r.get("id")) == str(msg.from_user.id)), {})
    info = f"Имя: {ctx.get('name','?')}, Ниша: {ctx.get('niche','?')}, Цель: {ctx.get('goal','?')}"
    prompt = [
        {"role": "system", "content": f"Ты Элиан с инфой: {info}"},
        {"role": "user", "content": msg.text}
    ]
    try:
        resp = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.9)
        answer = resp.choices[0].message.content
        sheet_chat.append_row([datetime.now(TZ).strftime("%Y‑%m‑%d %H:%M"), ctx.get("name",""), msg.from_user.id, msg.text])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(answer)
    except Exception as e:
        print("Free chat error:", e)
        await msg.answer("⚠️ Ой, я заглючила — попробуй ещё раз 🙈")

async def followup_checker():
    while True:
        today = datetime.now(TZ).strftime("%Y‑%m‑%d")
        rows = sheet_schedule.get_all_records()
        for r in rows:
            if r.get("date") == today:
                try:
                    uid, contact, reason = r.get("user_id"), r.get("contact"), r.get("reason")
                    txt = "✨ Напоминаю о себе!" if reason == "followup_1" else "⏰ Я всё ещё готова помочь!"
                    await bot.send_message(int(uid), txt)
                except Exception as e:
                    print("Bot send followup error:", e)
        await asyncio.sleep(6 * 3600)

async def main():
    asyncio.create_task(followup_checker())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
