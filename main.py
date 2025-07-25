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

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку ✍️", callback_data="start_form")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="🗾 Отзывы", callback_data="feedback")]
])

caption = (
    "💫 Привет, солнце 🌞\n\n"
    "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
    "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов.\n\n"
    "Вот 4 живых примера:\n🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n🎓 @santafe2025_bot\n\n"
    "📌 Все боты:\n• ведут расписание и память\n• отвечают на вопросы\n• продают\n• напоминают клиенту\n\n"
    "Хочешь такого же? Я помогу. Нажми кнопку ниже ✍️"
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
    await msg.answer("🛠 Чем ты занимаешься?")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что бы ты хотел доверить мне?")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где ты ловишь клиентов?")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой у тебя бюджет?")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Контакт — @юзернейм или номер")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

    today = now.split(" ")[0]
    records = sheet_schedule.get_all_values()[1:]
    count_today = sum(1 for row in records if row and row[0] == today)
    if count_today >= 3:
        await msg.answer("⛔️ Сегодня уже много заявок. Хочешь, подберу свободный день?")
    else:
        sheet_schedule.append_row([today, now.split(" ")[1], "Презентация", data.get("name"), data.get("contact")])

    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("contact")
    ])

    await bot.send_message(OWNER_ID,
        f"📩 Новая заявка\n\nИмя: {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nТрафик: {data.get('traffic')}\nБюджет: {data.get('budget')}\nКонтакт: {data.get('contact')}\nВремя: {now}")
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь 😎")
    await state.clear()

@router.callback_query(F.data == "services")
async def cb_services(callback: CallbackQuery):
    text = (
        "👋 <b>Привет!</b>\n"
        "Вот примеры ботов: @SofaMasterBot, @DetailingShowroomBot, @SmartCloser15Bot\n\n"
        "<b>Тарифы:</b>\n"
        "🔥 STARTER — 30 000 ₽\n• Заявки\n• AI\n• Таблицы\n"
        "🚀 BUSINESS — 45 000 ₽\n• + Расписание\n• + Напоминания\n• + Адаптация\n"
        "👑 ULTIMATE — 75 000 ₽\n• + Админ\n• + Оплата, CRM\n• + Поддержка и AI\n"
        "🎁 <b>Акции:</b> -3 000 ₽ за клиента (до 30 000 ₽ скидка) + бонусы за наш тег"
    )
    await callback.message.answer(text)
    await callback.answer()

@router.callback_query(F.data == "use_cases")
async def cb_usecases(callback: CallbackQuery):
    await callback.message.answer("📍 Боты для: студий, курсов, мастеров, СТО, онлайн-записи и др. Хочешь кейс? Напиши!")
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def cb_feedback(callback: CallbackQuery):
    await callback.message.answer("🧾 Отзывы: ‘бот окупился за 7 дней’, ‘удобно и просто’, ‘не теряем клиентов’. Хочешь скрины?")
    await callback.answer()

@router.message()
async def free_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    context = next((r for r in memory if str(r.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    info = f"Имя: {name}, Ниша: {context.get('niche')}, Цель: {context.get('goal')}, Трафик: {context.get('traffic')}, Бюджет: {context.get('budget')}"

    prompt = [
        {"role": "system", "content": f"Ты — Telegram-ассистентка Элиан. Общайся тёпло, умно, вдохновляюще. Учитывай: {info}"},
        {"role": "user", "content": msg.text}
    ]
    try:
        res = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.85)
        reply = res.choices[0].message.content
        sheet_chat.append_row([datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), name, msg.from_user.id, msg.text])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        print("GPT error:", e)
        await msg.answer("⚠️ Ошибка. Попробую снова позже")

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
    new_row = {h: "" for h in headers}; new_row["id"] = user_id; new_row[field] = value
    values = [new_row.get(h, "") for h in headers]
    sheet_memory.append_row(values)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[\w.-]+@[\w.-]+"
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result[key] = match.group(0).strip()
    return result

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
