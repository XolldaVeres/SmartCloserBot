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
    await msg.answer("А в какой ты сфере крутишься? Расскажи мне 💼")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("И чего ты хочешь от своего бота? Чтобы продавал, очаровывал, записывал — я найду решение ✨")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("А какой у нас бюджет? Только честно 😉 — я найду решение для любой кошелёк.")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text.strip())
    await state.set_state(Form.urgency)
    await msg.answer("Отлично, поняла! А насколько срочно тебе нужен бот? ⏳ (ASAP, 1–2 недели, месяц)")

@router.message(Form.urgency)
async def form_urgency(msg: Message, state: FSMContext):
    await state.update_data(urgency=msg.text.strip())
    await state.set_state(Form.confirm)
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 STARTER — 30 000 ₽", callback_data="tariff_starter")],
        [InlineKeyboardButton(text="🚀 BUSINESS — 50 000 ₽", callback_data="tariff_business")],
        [InlineKeyboardButton(text="👑 ULTIMATE — 70 000 ₽", callback_data="tariff_ultimate")],
        [InlineKeyboardButton(text="🛠 По договорённости", callback_data="tariff_custom")]
    ])
    await msg.answer("Теперь выбери, что тебе по душе 💎", reply_markup=buttons)

@router.callback_query(F.data.startswith("tariff_"))
async def confirm_tariff(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    tariff = callback.data.replace("tariff_", "").capitalize()
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    schedule = sheet_schedule.get_all_records()
    count_today = sum(1 for row in schedule if row.get("Дата") == today)

    if count_today >= 3:
        next_day = (datetime.now(TZ) + timedelta(days=1)).strftime("%Y-%m-%d")
        await callback.message.answer(f"На сегодня уже 3 записи 💼 Давай запишу тебя на завтра — {next_day} ✨")
        target_day = next_day
    else:
        target_day = today

    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    row = [now, callback.from_user.full_name, str(callback.from_user.id), data.get("name"), data.get("niche"), data.get("goal"), data.get("budget"), data.get("urgency"), tariff, target_day]
    sheet_app.append_row(row)
    sheet_schedule.append_row([target_day, data.get("name"), tariff, data.get("urgency"), str(callback.from_user.id)])
    sheet_chat.append_row([now, data.get("name"), str(callback.from_user.id), "Тариф: " + tariff, "Заявка записана"])

    await callback.message.answer("Заявка принята 🌟 Если хочешь оплатить сейчас — нажми 💳 Оплата или просто напиши, обсудим твой вариант 💬")
    await state.clear()

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "<b>💸 Тарифы:</b>\n\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n• Приём заявок\n• AI-ответы\n• Таблица заявок\n\n"
        "🚀 <b>BUSINESS — 50 000 ₽</b>\n• Всё из Starter\n• Умное расписание + напоминания\n• Адаптация под нишу\n\n"
        "👑 <b>ULTIMATE — 70 000 ₽</b>\n• Всё из Business\n• Подключение оплаты, CRM, кастомного AI\n• Поддержка, автоматизация, доработка под бизнес\n\n"
        "🛠 <b>По договорённости</b> — под любой бюджет: и попроще, и мощный проект под ключ.",
        parse_mode="HTML"
    )

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где мои клоны уже применяются:\n\n"
        "• студии мебели и диванов 🛋\n"
        "• СТО и авто-детейлинг 🚗\n"
        "• стоматологии и клиники 🦷\n"
        "• репетиторы и коучи 📚\n"
        "• салоны красоты и бровисты 💅\n"
        "• психологи, астрологи 🔮\n"
        "• детские сады и школы 👶\n"
        "• фотографы и видеографы 📸\n"
        "• клининг и ремонт 🧼🔧\n"
        "• онлайн-курсы и марафоны 🎓\n"
        "• турагентства и эвенты ✈️\n"
        "• и ещё 50+ направлений 🎯"
    )

@router.callback_query(F.data == "payment")
async def payment(callback: CallbackQuery):
    await callback.message.answer(
        "💳 <b>Оплата:</b>\n"
        "Перевод на Сбербанк: 89990804597\n"
        "Имя получателя: Василий Осипов Романович\n\n"
        "После оплаты просто напиши — я всё зафиксирую 🧾\n\n"
        "🏆 Бонусы:\n"
        "• –3 000 ₽ за каждого приведённого клиента (до 10)\n"
        "• –30 000 ₽ за 10 оплаченных рекомендаций\n"
        "• –3 000 ₽ за наш тег внутри бота ✨\n\n"
        "Ты — один из немногих, кто застал акцию: сейчас можно забрать бота за 30 000 ₽. После — цена вернётся к обычной. Хочешь успеть — напиши прямо сейчас."
        , parse_mode="HTML")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
