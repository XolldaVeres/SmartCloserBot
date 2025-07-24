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
    budget = State()
    urgency = State()
    tariff = State()
    confirm_payment = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="💳 Оплата", callback_data="payment")]
])

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Привет! Как тебя звать? (Без шуток, серьёзно 😊)")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(Form.niche)
    await msg.answer("Отлично! В какой ты нише (сфера, бизнес, проект)?")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("Чего бы хотелось от бота? Продаж? Автоматизации? Уюта? 😎")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("Какой примерно бюджет готов выделить? Можно в рублях, не бойся 🙂")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    budget = re.findall(r"\d{2,6}", msg.text.replace(" ", ""))
    if budget:
        await state.update_data(budget=budget[0])
        await state.set_state(Form.urgency)
        await msg.answer("Насколько срочно нужен бот? (ASAP, 1–2 недели, месяц)")
    else:
        await msg.answer("Не могу распознать сумму 😔 Напиши число, например: 30000")

@router.message(Form.urgency)
async def form_urgency(msg: Message, state: FSMContext):
    await state.update_data(urgency=msg.text.strip())
    await state.set_state(Form.tariff)
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 STARTER — 30 000 ₽", callback_data="tariff_30")],
        [InlineKeyboardButton(text="🚀 BUSINESS — 50 000 ₽", callback_data="tariff_50")],
        [InlineKeyboardButton(text="👑 ULTIMATE — 70 000 ₽", callback_data="tariff_70")]
    ])
    await msg.answer("Выбери тариф, который тебе ближе:", reply_markup=buttons)

@router.callback_query(F.data.startswith("tariff_"))
async def select_tariff(callback: CallbackQuery, state: FSMContext):
    tariff = callback.data.replace("tariff_", "")
    await state.update_data(tariff=tariff)
    await state.set_state(Form.confirm_payment)
    await callback.message.answer(
        "Перевод на Сбербанк:\n📱 89990804597\nИмя получателя: Василий Осипов Романович\n\nПосле оплаты нажми кнопку \"💳 Оплачено\" и напиши \"перевёл\" — я зафиксирую 🧾",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            [InlineKeyboardButton(text="💳 Оплачено", callback_data="paid")]
        ]])
    )

@router.callback_query(F.data == "paid")
async def confirm_paid(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    row = [now, callback.from_user.full_name, str(callback.from_user.id), data.get("name"), data.get("niche"), data.get("goal"), data.get("budget"), data.get("urgency"), data.get("tariff"), "Оплачено"]
    sheet_app.append_row(row)
    sheet_chat.append_row([now, data.get("name"), str(callback.from_user.id), "Тариф: " + data.get("tariff"), "Оплата подтверждена"])
    await callback.message.answer("Спасибо! Оплата зафиксирована. Мы на связи 💬")
    await state.clear()

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "<b>💸 Тарифы:</b>\n\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n• Приём заявок\n• AI-ответы\n• Таблица заявок\n\n"
        "🚀 <b>BUSINESS — 50 000 ₽</b>\n• Всё из Starter\n• Умное расписание + напоминания\n• Адаптация под нишу\n\n"
        "👑 <b>ULTIMATE — 70 000 ₽</b>\n• Всё из Business\n• Админ-панель\n• Подключение оплаты, CRM, кастомного AI\n• Поддержка, автоматизация, доработка под бизнес",
        parse_mode="HTML"
    )

@router.callback_query(F.data == "payment")
async def payment_info(callback: CallbackQuery):
    await callback.message.answer(
        "Перевод на Сбербанк:\n📱 89990804597\nИмя получателя: Василий Осипов Романович\n\nПосле оплаты — нажми кнопку \"💳 Оплачено\" и напиши \"перевёл\" — я всё зафиксирую 🧾"
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
