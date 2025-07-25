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

import openai
from openai import OpenAI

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

# Новый клиент OpenAI 1.x
openai_client = OpenAI(api_key=OPENAI_API_KEY)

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
        "💫 Привет, солнце 🌞\n\n"
        "Я — <b>Элеан</b>, твоя AI-девушка и будущий отдел продаж, поддержки и презентации. Работаю 24/7, не болею, не устаю.\n\n"
        "Мои клоны уже приносят заявки:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n🎓 @santafe2025_bot\n\n"
        "📌 Что я умею:\n• Вести память\n• Отвечать умно\n• Продавать услуги\n• Вести расписание\n\n"
        "Хочешь такую — нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Начнём магию ✨ Как тебя зовут, солнышко? (Например: Антон)")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(Form.niche)
    await msg.answer("А чем занимаешься? 😉 (Например: онлайн-школа по маркетингу, автосервис...)")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text.strip())
    await state.set_state(Form.goal)
    await msg.answer("И чего ты ждёшь от своего бота? 💬 (Например: заявки, автоматизация, продажи...)")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text.strip())
    await state.set_state(Form.budget)
    await msg.answer("А бюджет какой планируешь? 💸 (Пример: 30 000 / до 50 000 / под ключ)")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text.strip())
    await state.set_state(Form.urgency)
    await msg.answer("И на когда нужен бот? ⏰ (Пример: ASAP / в течение недели / до конца месяца)")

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
    await msg.answer("Последний штрих: выбери вариант, что тебе ближе по душе 💖", reply_markup=buttons)

@router.callback_query(F.data.startswith("tariff_"))
async def confirm_tariff(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    tariff = callback.data.replace("tariff_", "").capitalize()
    now = datetime.now(TZ)
    now_str = now.strftime("%Y-%m-%d %H:%M")
    today = now.strftime("%Y-%m-%d")

    schedule = sheet_schedule.get_all_records()
    count_today = sum(1 for row in schedule if row.get("Дата") == today)
    target_day = (now + timedelta(days=1)).strftime("%Y-%m-%d") if count_today >= 3 else today

    user_id = str(callback.from_user.id)
    name = data.get("name")
    niche = data.get("niche")
    goal = data.get("goal")
    budget = data.get("budget")
    urgency = data.get("urgency")

    sheet_app.append_row([now_str, callback.from_user.full_name, user_id, name, niche, goal, budget, urgency, tariff, target_day])
    sheet_schedule.append_row([target_day, name, tariff, urgency, user_id])
    sheet_chat.append_row([now_str, name, user_id, "Тариф: " + tariff, "Заявка записана"])

    update_client_memory(user_id, {
        "name": name,
        "niche": niche,
        "goal": goal,
        "budget": budget,
        "urgency": urgency
    })

    await bot.send_message(OWNER_ID, f"🌟 Новая заявка от @{callback.from_user.username or name}:\n"
                                     f"Имя: {name}\nНиша: {niche}\nЦель: {goal}\nБюджет: {budget}\nСрочность: {urgency}\n"
                                     f"Тариф: {tariff}")
    await callback.message.answer("Заявка принята 🌟 Если хочешь оплатить сейчас — нажми 💳 Оплата или просто напиши — обсудим 💬")
    await state.clear()
def update_client_memory(user_id: str, data: dict):
    memory = sheet_memory.get_all_values()
    headers = memory[0]
    rows = memory[1:]

    for i, row in enumerate(rows):
        if row[0] == user_id:
            for key, value in data.items():
                if key in headers:
                    row[headers.index(key)] = value
            sheet_memory.update([row], f"A{i+2}")
            return

    new_row = [user_id] + [data.get(h, "") for h in headers[1:]]
    sheet_memory.append_row(new_row)


def extract_fields_from_text(text: str) -> dict:
    fields = {}
    patterns = {
        "name": r"(?:меня\s+зовут|я\s+)([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(занимаюсь|работаю|по нише)\s+([а-яёa-zA-Z\s\-]+)",
        "goal": r"(хочу|ищу|нужно|интересует).{0,30}(бот|автоматизац|ассистент)",
        "budget": r"(бюджет|до|в районе)\s*(\d{2,6})",
        "urgency": r"(срочно|asap|в течение|нужно через)\s*([а-яёa-zA-Z0-9\s]+)",
        "contact": r"(@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)",
        "city": r"(я из|город)\s+([а-яёa-zA-Z\s\-]+)"
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields[key] = match.group(2) if match.lastindex and match.lastindex >= 2 else match.group(1)
    
    return fields


@router.message(F.text)
async def gpt_reply(msg: Message, state: FSMContext):
    user_id = str(msg.from_user.id)
    text = msg.text.strip()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, msg.from_user.full_name, user_id, text])

    memory_data = sheet_memory.get_all_values()
    headers = memory_data[0]
    context = {}
    for row in memory_data[1:]:
        if row[0] == user_id:
            context = dict(zip(headers, row))
            break

    chat_records = sheet_chat.get_all_values()
    user_history = [{"role": "user", "content": row[3]} for row in chat_records if row[2] == user_id][-5:]

    intro = (
        "Ты — Элеан. AI-девушка, которая продаёт Telegram-ботов.\n"
        "Ты ведёшь себя легко, тепло, шутливо, задаёшь уточняющие вопросы, подводишь к заявке или продаже.\n"
        "Помогаешь выбрать тариф, объясняешь отличия. Не повторяешься. Вспоминаешь прошлый диалог."
    )

    prompt = [{"role": "system", "content": intro}]
    if context:
        ctx = ", ".join([f"{k}: {v}" for k, v in context.items() if v])
        prompt.append({"role": "system", "content": f"Контекст клиента: {ctx}"} )
    prompt += user_history
    prompt.append({"role": "user", "content": text})

    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=prompt,
        temperature=0.6,
        max_tokens=400
    )
    reply = response.choices[0].message.content.strip()

    extracted = extract_fields_from_text(text)
    if extracted:
        update_client_memory(user_id, extracted)

    remembered_line = f"😉 Кстати, ты писала, что хочешь: <b>{context['goal']}</b>\n\n" if context.get("goal") else ""
    await msg.answer(f"{remembered_line}{reply}", parse_mode="HTML")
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
        "• коучи, репетиторы, марафоны 📚\n"
        "• салоны красоты 💅\n"
        "• психологи, астрологи 🔮\n"
        "• фотографы и студии 📸\n"
        "• онлайн-школы и курсы 🎓\n"
        "• турагентства ✈️\n"
        "• и ещё 50+ направлений 🌟"
    )

@router.callback_query(F.data == "payment")
async def payment(callback: CallbackQuery):
    await callback.message.answer(
        "💳 <b>Оплата:</b>\n"
        "Сбербанк: 89990804597\n"
        "Получатель: Василий Осипов Романович\n\n"
        "После оплаты — просто напиши, я всё зафиксирую ✍️\n\n"
        "🏆 Бонусы:\n"
        "• –3 000 ₽ за каждого клиента\n"
        "• –30 000 ₽ за 10 рекомендаций\n"
        "• –3 000 ₽ за мой тег в твоём боте ✨\n\n"
        "Хочешь забрать бота по акции — пиши скорее!"
    )

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    async def main():
        await dp.start_polling(bot)
    asyncio.run(main())
