import os, json, asyncio, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import gspread, pytz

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

client = gspread.service_account_from_dict(CREDENTIALS_JSON)
sheet = client.open_by_url(GOOGLE_SHEET_URL)
sheet_app = sheet.worksheet("Заявки")
sheet_schedule = sheet.worksheet("Расписание")
sheet_memory = sheet.worksheet("Память")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    budget = State()
    urgency = State()
    contact = State()
    confirm = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="💳 Оплата", callback_data="payment")]
])

@router.message(F.text == "/start")
async def start(msg: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 <b>Привет, солнце!</b> ☀️\n\n"
        "Я не просто Telegram-бот. Я — твой отдел продаж и презентации. 24/7. Без усталости 💼\n\n"
        "Вот 4 примера, которые уже приносят заявки:\n"
        "🛋 <b>@SofaMasterBot</b>\n"
        "🚘 <b>@DetailingShowroomBot</b>\n"
        "🎀 <b>@SmartCloser15Bot</b>\n"
        "🎓 <b>@santafe2025_bot</b>\n\n"
        "📌 Они: записывают, напоминают, ведут клиента, продают.\n\n"
        "✨ Ты отдыхаешь — я работаю за тебя. Надёжно, красиво, умно."
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Начнём волшебство ✨ Как тебя зовут, красавчик? 😉")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(Form.niche)
    await msg.answer("А в какой ты сфере крутишься? 🔎 (Например: мебель, клиника, курсы, салоны...) 💼")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("И чего ты хочешь от своего бота? 🤖\nПродаж? Записей? Уютной воронки? — я всё могу 💫")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("А какой у нас бюджет? 💰 Только честно 😉 — я найду решение для любого кошелька 🧠")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text.strip())
    await state.set_state(Form.urgency)
    await msg.answer("Отлично, поняла! А насколько срочно тебе нужен бот? ⏳\n(Напиши: ASAP, 1–2 недели, не спешу и т.п.)")

@router.message(Form.urgency)
async def form_urgency(msg: Message, state: FSMContext):
    await state.update_data(urgency=msg.text.strip())
    await state.set_state(Form.contact)
    await msg.answer("И последнее: куда мне скинуть детали, если что? 📞\nОставь телеграм @юзер, номер или почту 💬")

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text.strip())
    await state.set_state(Form.confirm)
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 STARTER — 30 000 ₽", callback_data="tariff_starter")],
        [InlineKeyboardButton(text="🚀 BUSINESS — 50 000 ₽", callback_data="tariff_business")],
        [InlineKeyboardButton(text="👑 ULTIMATE — 70 000 ₽", callback_data="tariff_ultimate")],
        [InlineKeyboardButton(text="🛠 По договорённости", callback_data="tariff_custom")]
    ])
    await msg.answer("Теперь выбери, что тебе по душе 💎\n(Или выбери по договорённости — обсудим подробнее ✍️)", reply_markup=buttons)

@router.callback_query(F.data.startswith("tariff_"))
async def confirm_tariff(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    tariff = callback.data.replace("tariff_", "").capitalize()
    now = datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M")
    schedule = sheet_schedule.get_all_records()
    count_today = sum(1 for row in schedule if row.get("Дата") == today)

    if count_today >= 3:
        next_day_dt = now + timedelta(days=1)
        target_day = next_day_dt.strftime("%Y-%m-%d")
        target_time = "15:00"
        readable_date = next_day_dt.strftime("%d.%m в %H:%M")
        await callback.message.answer(f"На сегодня уже 3 записи 💼 Давай запишу тебя на завтра — {readable_date} ✨")
    else:
        target_day = today
        target_time = time
        await callback.message.answer(f"Записала тебя на сегодня в {target_time} ✨")

    row_time = f"{target_day} {target_time}"
    row = [now.strftime("%Y-%m-%d %H:%M"), callback.from_user.full_name, str(callback.from_user.id), data.get("name"), data.get("niche"), data.get("goal"), data.get("budget"), data.get("urgency"), data.get("contact"), tariff, row_time]
    sheet_app.append_row(row)
    sheet_schedule.append_row([target_day, data.get("name"), tariff, data.get("urgency"), data.get("contact"), str(callback.from_user.id), target_time])
    sheet_chat.append_row([now.strftime("%Y-%m-%d %H:%M"), data.get("name"), str(callback.from_user.id), "Тариф: " + tariff, "Заявка записана"])

    await callback.message.answer("Заявка принята 🌟 Если хочешь оплатить сейчас — нажми 💳 Оплата или просто напиши, обсудим твой вариант 💬")
    await state.clear()
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
