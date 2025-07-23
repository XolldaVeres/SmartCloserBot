import os, json, asyncio, re
from datetime import datetime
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
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")]
])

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

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я — Элиан, Telegram-ассистентка, которая закрывает клиентов вместо тебя.\n\n"
        "Мои коллеги уже приносят заявки:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n🎓 @santafe2025_bot\n\n"
        "📌 Что я умею:\n"
        "• общаюсь как человек 🤖\n"
        "• веду заявки и напоминания 📅\n"
        "• отвечаю 24/7 без усталости ☕\n"
        "• подстраиваюсь под нишу 🧩\n\n"
        "Хочешь такого же? Жми кнопку ниже ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Как тебя зовут? (например, Алексей)")
    await callback.answer()

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("Чем занимаешься? (например: студия мебели, стоматология, коучинг)")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("Что хочешь автоматизировать? (например: заявки, расписание, ответы)")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("Откуда клиенты? (Instagram, сайт, Авито, сарафан и т.п.)")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("Какой бюджет планируешь? (например: 30к, до 50к)")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("Оставь контакт — @юзернейм, телефон или почта")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name", ""), data.get("niche", ""), data.get("goal", ""),
        data.get("traffic", ""), data.get("budget", ""), data.get("contact", "")
    ])
    await bot.send_message(
        OWNER_ID,
        f"📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🏷 Ниша: {data.get('niche')}\n"
        f"🎯 Цель: {data.get('goal')}\n"
        f"🚀 Трафик: {data.get('traffic')}\n"
        f"💰 Бюджет: {data.get('budget')}\n"
        f"📞 Контакт: {data.get('contact')}\n"
        f"🕒 Время: {now}"
    )
    await msg.answer("✅ Спасибо! Заявка отправлена. Мы с тобой скоро свяжемся 🙌")
    await state.clear()

@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    text = (
        "💼 <b>Telegram-боты, которые реально работают</b>\n\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n"
        "• Заявки 24/7\n• AI-ответы\n• Таблица заявок\n\n"
        "🚀 <b>BUSINESS — 45 000 ₽</b>\n"
        "• Всё из STARTER\n• Умное расписание\n• Напоминания\n• Адаптация под нишу\n\n"
        "👑 <b>ULTIMATE — 75 000 ₽</b>\n"
        "• Всё из BUSINESS\n• Онлайн-оплата, CRM\n• Админ-панель\n• Углублённый интеллект\n\n"
        "💎 <i>Акция:</i> 150 000 ₽ → от 30 000 ₽ (первые кейсы)\n\n"
        "🎁 <b>Бонусы:</b> –5к за друга, –3к за тег\n"
        "📩 Пиши 👉 @CVmorion"
    )
    await callback.message.answer(text)
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    album = [
        InputMediaPhoto(media=FSInputFile("images/reviews/phot1.jpg")),
        InputMediaPhoto(media=FSInputFile("images/reviews/phot2.jpg")),
        InputMediaPhoto(media=FSInputFile("images/reviews/phot3.jpg"))
    ]
    await callback.message.answer("🧾 Вот примеры отзывов клиентов:")
    await callback.message.answer_media_group(media=album)
    await callback.answer()

@router.message()
async def free_chat(msg: Message):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Трафик: {memory.get('traffic')}, Бюджет: {memory.get('budget')}"
        prompt = [
            {"role": "system", "content": (
                "Ты — Telegram-ассистентка по имени Элиан. Умная, уверенная, чуть дерзкая, но всегда заботливая. "
                "Ты знаешь, как вести клиента к решению и создаёшь ощущение, что с тобой легко. "
                "Общайся живо, без формальностей, с лёгким юмором. Используй инфу о клиенте: " + context
            )},
            {"role": "user", "content": msg.text}
        ]
        save_chat_message(msg.from_user.id, name, msg.text)
        extracted = extract_fields_from_text(msg.text)
        for key, val in extracted.items():
            save_memory(msg.from_user.id, key, val)
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.85)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        await msg.answer("⚠️ Упс, что-то пошло не так. Попробуй позже.")
        print("free_chat error:", e)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
