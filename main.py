import os, json, asyncio, re, string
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
sheet_memory = sheet.worksheet("Память")
sheet_schedule = sheet.worksheet("Расписание")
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
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие 🤝\n\n"
        "Вот 4 живых примера, которые реально приносят заявки 💼:\n\n"
        "🛋 <b>@SofaMasterBot</b> — студия по продаже диванов\n"
        "🚘 <b>@DetailingShowroomBot</b> — детейлинг-студия\n"
        "🎀 <b>@SmartCloser15Bot</b> — я сама, презентационный бот\n"
        "🎓 <b>@santafe2025_bot</b> — франшиза детского сада\n\n"
        "📌 <i>Все боты работают полностью автономно:</i>\n"
        "• 📅 ведут расписание и память\n"
        "• 🤖 отвечают на вопросы\n"
        "• 💵 продают услуги\n"
        "• 🔔 напоминают клиенту\n\n"
        "Ты отдыхаешь — <b>бот работает за тебя</b> 💫\n\n"
        "✨ Хочешь такого же? Нажми кнопку ниже и расскажи немного о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Как тебя зовут? 😊")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(Form.niche)
    await msg.answer("В какой нише ты работаешь? (Например: мебель, стоматология, коучинг)")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("Что тебе нужно от бота? Продажи, поддержка, запись, презентация? ✨")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("А какой у нас бюджет? Только честно 😉 — я найду решение для любого кошелька")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    digits = re.findall(r"\d{2,6}", msg.text.replace(" ", ""))
    if digits:
        await state.update_data(budget=digits[0])
        await state.set_state(Form.urgency)
        await msg.answer("Когда хочешь запустить? Сегодня, на днях, через неделю? 🗓")
    else:
        await msg.answer("Не могу распознать сумму 😔 Напиши, например: 30000")

@router.message(Form.urgency)
async def form_urgency(msg: Message, state: FSMContext):
    await state.update_data(urgency=msg.text.strip())
    await state.set_state(Form.contact)
    await msg.answer("Как с тобой связаться? Напиши Telegram, телефон или email 📞")

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text.strip())
    await state.set_state(Form.confirm)

    data = await state.get_data()
    today = datetime.now(TZ).date()
    records = sheet_schedule.get_all_values()[1:]
    dates_today = [r for r in records if r[0] == today.strftime("%Y-%m-%d")]

    if len(dates_today) >= 3:
        next_day = today + timedelta(days=1)
        slot = f"{next_day.strftime('%d.%m')} в 15:00"
        await msg.answer(f"На сегодня мест нет 😢 Записать тебя на завтра — {slot}?")
        schedule_date = next_day.strftime("%Y-%m-%d")
    else:
        schedule_date = today.strftime("%Y-%m-%d")
        await msg.answer("Записала тебя на сегодня в 15:00 — если что, поправим 💬")

    sheet_app.append_row([
        datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        data.get("name"),
        data.get("niche"),
        data.get("goal"),
        data.get("budget"),
        data.get("urgency"),
        data.get("contact"),
        schedule_date
    ])

    sheet_schedule.append_row([schedule_date, data.get("name"), data.get("budget"), data.get("contact")])
    await msg.answer("Спасибо! Всё записала. Скоро свяжусь 💬")
    await state.clear()

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "<b>💸 Тарифы:</b>\n\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n• Приём заявок\n• AI-ответы\n• Таблица заявок\n\n"
        "🚀 <b>BUSINESS — 50 000 ₽</b>\n• Всё из Starter\n• Умное расписание + напоминания\n• Адаптация под нишу\n\n"
        "👑 <b>ULTIMATE — 70 000 ₽</b>\n• Всё из Business\n• Подключение оплаты, CRM\n• Поддержка, доработка, кастомный AI\n\n"
        "🤝 По договорённости — под задачи и бюджет 💬",
        parse_mode="HTML")

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где используется мой интеллект:
• студии и мастерские 🛋\n• стоматологии 🦷\n• автосервисы и СТО 🚘\n• коучи и репетиторы 📚\n• салоны красоты 💅\n• фотографы, школы, клиники, курсы 🎓"
    )

@router.callback_query(F.data == "payment")
async def payment_info(callback: CallbackQuery):
    await callback.message.answer(
        "💳 <b>Оплата:</b>\nПеревод на Сбербанк:\n📱 89990804597\nИмя получателя: Василий Осипов Романович\n\nПосле оплаты — просто напиши Элиан, она всё зафиксирует 🧾",
        parse_mode="HTML")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
