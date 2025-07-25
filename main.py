import os, json, asyncio, re
from datetime import datetime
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
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 4 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact"]
            sheet_memory.append_row(headers)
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
    except Exception as e:
        print("save_memory error:", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id")) == str(user_id):
                return row
    except:
        return {}
    return {}
@router.callback_query(F.data == "start_form")
async def start_form(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("Как тебя зовут? 😊")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await msg.answer("Чем ты занимаешься или из какой ниши? 🏷️")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await msg.answer("Какая цель? Что хочешь от бота? 🎯")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await msg.answer("Откуда трафик? Реклама, инста? 📣")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await msg.answer("Какой бюджет или вилка? 💸")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await msg.answer("Оставь контакт для связи (телефон, @ник, почта) 📱")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    row = [
        datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        msg.from_user.full_name,
        str(msg.from_user.id),
        data.get("name", ""),
        data.get("niche", ""),
        data.get("goal", ""),
        data.get("traffic", ""),
        data.get("budget", ""),
        data.get("contact", "")
    ]
    sheet_app.append_row(row)
    await msg.answer("✅ Готово! Спасибо, скоро свяжемся 🙌")

def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холод
def save_chat_message(user_id: int, name: str, text: str):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([now, name, str(user_id), text])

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
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
        prompt = [
            {"role": "system", "content": "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная и харизматичная девушка с лёгким юмором. Ты поддерживаешь, мотивируешь и аккуратно подталкиваешь к заказу Telegram-бота. Используй: " + context},
            {"role": "user", "content": msg.text}
        ]
        save_chat_message(msg.from_user.id, name, msg.text)
        extracted = extract_fields_from_text(msg.text)
        for key, val in extracted.items():
            save_memory(msg.from_user.id, key, val)
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.8)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        await msg.answer("⚠️ Упс, ошибка. Попробуй позже.")
        print("free_chat error:", e)

@router.callback_query(F.data == "services")
async def services_handler(call: CallbackQuery):
    await call.message.answer(
        "🔧 <b>Услуги и цены:</b>\n\n"
        "🛋 @SofaMasterBot\n"
        "🚘 @DetailingShowroomBot\n"
        "🎀 @SmartCloser15Bot\n"
        "🎓 @santafe2025_bot\n\n"
        "<b>1. Базовый</b> — от 20 000 ₽\n"
        "• заявки + AI + таблицы\n\n"
        "<b>2. Стандарт</b> — 45 000 ₽\n"
        "• + расписание + напоминания\n\n"
        "<b>3. Премиум</b> — 75 000 ₽\n"
        "• всё + автоматизация + админка\n\n"
        "🎁 Индивидуально можно дороже/дешевле\n"
        "💌 Помогу выбрать, просто напиши ✍️"
    )

@router.callback_query(F.data == "use_cases")
async def use_cases_handler(call: CallbackQuery):
    await call.message.answer(
        "📍 Где применяются боты:\n\n"
        "• Детейлинг\n• Мебель\n• Курсы\n• Репетиторы\n• Стоматологии\n• Детские сады\n• Салоны красоты\n"
        "• Фитнес клубы\n• СТО\n• Аренда\n• Автосервисы\n• Веб-студии\n• Консалтинг\n• Онлайн-запись и т.д."
    )

@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    try:
        folder = "images/reviews"
        for name in os.listdir(folder):
            path = os.path.join(folder, name)
            if name.lower().endswith(("png", "jpg", "jpeg")):
                await call.message.answer_photo(FSInputFile(path))
    except Exception as e:
        await call.message.answer("⚠️ Не удалось загрузить отзывы.")
        print("feedback error:", e)

@router.callback_query(F.data == "chat")
async def chat_handler(call: CallbackQuery):
    await call.message.answer("💬 Просто напиши — я отвечу и подскажу 🤖")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
