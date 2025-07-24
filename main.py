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

@router.message(F.text == "/start")
async def start_command(msg: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 4 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot\n"
        "🚘 @DetailingShowroomBot\n"
        "🎀 @SmartCloser15Bot\n"
        "🎓 @santafe2025_bot\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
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
    await msg.answer("Записала! А в какой ты сфере крутишься? Расскажи мне 💼")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("И чего ты хочешь от своего бота? Чтобы продавал, очаровывал, записывал клиентов? 💡")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("А какой у нас бюджет? Только честно 😊 — я найду решение под любой кошелёк.")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    budget = re.findall(r"\d{2,6}", msg.text.replace(" ", ""))
    if budget:
        await state.update_data(budget=budget[0])
        await state.set_state(Form.urgency)
        await msg.answer("Отлично, поняла! А насколько срочно тебе нужен бот? 🕒 (ASAP, 1–2 недели, месяц)")
    else:
        await msg.answer("Ой, не могу уловить сумму 😅 Напиши просто число, например: 30000")

@router.message(Form.urgency)
async def form_urgency(msg: Message, state: FSMContext):
    await state.update_data(urgency=msg.text.strip())
    await state.set_state(Form.tariff)
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 STARTER — 30 000 ₽", callback_data="tariff_30")],
        [InlineKeyboardButton(text="🚀 BUSINESS — 50 000 ₽", callback_data="tariff_50")],
        [InlineKeyboardButton(text="👑 ULTIMATE — 70 000 ₽", callback_data="tariff_70")]
    ])
    await msg.answer("Теперь выбери, что тебе по душе 💎", reply_markup=buttons)

@router.callback_query(F.data.startswith("tariff_"))
async def select_tariff(callback: CallbackQuery, state: FSMContext):
    tariff = callback.data.replace("tariff_", "")
    await state.update_data(tariff=tariff)
    await state.set_state(Form.confirm_payment)
    await callback.message.answer(
        "Вау! Тогда вот как можно оплатить 🧾\n\n"
        "Перевод на Сбербанк:\n📱 89990804597\nИмя получателя: Василий Осипов Романович\n\nПосле оплаты нажми кнопку \"💳 Оплачено\" и напиши \"перевёл\" — я всё зафиксирую 💋",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💳 Оплачено", callback_data="paid")]])
    )

@router.callback_query(F.data == "paid")
async def confirm_paid(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    row = [now, callback.from_user.full_name, str(callback.from_user.id), data.get("name"), data.get("niche"), data.get("goal"), data.get("budget"), data.get("urgency"), data.get("tariff"), "Оплачено"]
    sheet_app.append_row(row)
    sheet_chat.append_row([now, data.get("name"), str(callback.from_user.id), "Тариф: " + data.get("tariff"), "Оплата подтверждена"])
    await callback.message.answer("Супер! Я записала оплату 💖 Скоро свяжемся — и начнём творить твой идеальный бот ✨")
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
