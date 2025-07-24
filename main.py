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
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")]
])

def save_memory(user_id: int, field: str, value: str):
    headers = sheet_memory.row_values(1)
    if field not in headers:
        headers.append(field)
       sheet_memory.update(values=[headers], range_name="A1")  # ✅ правильный порядок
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

def extract_fields_from_text(text: str) -> dict:
    result = {}
    if re.search(r"\b(меня зовут|я)\b", text, re.IGNORECASE):
        match = re.search(r"\b(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]{2,})", text, re.IGNORECASE)
        if match:
            result["name"] = match.group(2).strip()
    match = re.search(r"\b(до|в районе|около|бюджет)\s*(\d{2,6})", text, re.IGNORECASE)
    if match:
        result["budget"] = match.group(2).strip()
    contact_match = re.search(r"@\w{4,}|\+7\d{10}|\d{10}|[\w\.-]+@[\w\.-]+", text)
    if contact_match:
        result["contact"] = contact_match.group(0)
    return result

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

@router.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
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
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    files = sorted([f for f in listdir("images/reviews") if isfile(join("images/reviews", f))])
    album = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{name}")) for name in files]
    if album:
        await callback.message.answer("🧾 Вот реальные отзывы клиентов:")
        await callback.message.answer_media_group(media=album)
    else:
        await callback.message.answer("Папка с отзывами пуста. Добавь картинки в images/reviews/")
    await callback.answer()

# Продолжение на следующем фрагменте…
from aiogram.types import InputMediaPhoto, FSInputFile

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    try:
        files = sorted([
            f for f in listdir("images/reviews")
            if isfile(join("images/reviews", f)) and f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ])
        album = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{name}")) for name in files[:10]]
        if album:
            await callback.message.answer("🧾 Вот реальные отзывы клиентов:")
            await callback.message.answer_media_group(media=album)
        else:
            await callback.message.answer("Папка с отзывами пуста. Добавь картинки в images/reviews/")
    except Exception as e:
        await callback.message.answer("⚠️ Не удалось загрузить отзывы. Проверь папку или формат файлов.")
        print("Ошибка с отзывами:", e)
    await callback.answer()

# Обновлённая валидация имени и бюджета
import string

def is_valid_name(text):
    return text and text.strip().istitle() and 3 <= len(text.strip()) <= 20 and all(c not in string.punctuation for c in text)

def is_valid_budget(text):
    digits = re.findall(r"\d{2,6}", text.replace(" ", ""))
    return digits[0] if digits else None

# Пример использования в FSM (проверка имени)
@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    if not is_valid_name(msg.text):
        await msg.answer("👀 Напиши, пожалуйста, как тебя зовут (например: Алексей)")
        return
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 А чем ты занимаешься? (например: делаю сайты, коучу людей, чиню брови)")

# Подобная проверка может быть внедрена в блоке бюджета и автораспознавания
# Также добавим место для записи времени последнего взаимодействия:

def update_last_seen(user_id: int):
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    save_memory(user_id, "last_seen", now)

# Вызывается в каждом сообщении:
@router.message()
async def free_chat(msg: Message):
    update_last_seen(msg.from_user.id)
    # остальная логика ответа GPT как была

@router.message()
async def free_chat(msg: Message):
    update_last_seen(msg.from_user.id)
    memory = sheet_memory.get_all_records()
    context = next((row for row in memory if str(row.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    niche = context.get("niche", "")
    goal = context.get("goal", "")
    budget = context.get("budget", "")
    last_seen = context.get("last_seen", "")

    if name:
        greet = f"Привет, {name}! 😊"
    else:
        greet = "Привет! 😊"

    info = f"Имя: {name}, Ниша: {niche}, Цель: {goal}, Бюджет: {budget}, Последнее сообщение: {last_seen}"
    
    extracted = extract_fields_from_text(msg.text)
    for k, v in extracted.items():
        if k == "name" and not is_valid_name(v):
            continue
        if k == "budget":
            parsed = is_valid_budget(v)
            if parsed:
                save_memory(msg.from_user.id, k, parsed)
        else:
            save_memory(msg.from_user.id, k, v)

    if any(w in msg.text.lower() for w in ["цена", "стоимость", "сколько", "бюджет"]):
        if budget:
            b = int(budget)
            if b < 40000:
                offer = "🔥 Тебе подойдёт тариф STARTER — 30 000 ₽. Он включает заявки и AI-ответы."
            elif b < 70000:
                offer = "🚀 Тебе подойдёт тариф BUSINESS — 45 000 ₽. Там и расписание, и напоминания, и адаптация."
            else:
                offer = "👑 С твоим бюджетом рекомендую ULTIMATE — 75 000 ₽+. Всё под ключ, с админкой и интеграциями."
        else:
            offer = "💬 Напиши примерный бюджет — подскажу подходящий тариф."
        await msg.answer(f"{greet}\n{offer}")
        return

    prompt = [
        {"role": "system", "content": (
            "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная, игривая и заботливая девушка, "
            "которая ведёт клиента легко, тепло и с юмором. Ты не говоришь как бот. Ты строишь доверие, отвечаешь на любые вопросы и ведёшь к заявке.\n"
            f"Контекст: {info}"
        )},
        {"role": "user", "content": msg.text}
    ]
    try:
        openai_response = openai.chat.completions.create(
            model="gpt-4",
            messages=prompt,
            temperature=0.85
        )
        reply = openai_response.choices[0].message.content
        await msg.answer(reply)
        sheet_chat.append_row([datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), name or msg.from_user.full_name, str(msg.from_user.id), msg.text, reply])
    except Exception as e:
        await msg.answer("⚠️ Ой, что-то пошло не так, уже чищу проводочки 🙈")
        print("chat error:", e)

# Автофоллоуап — при входе, если нет заявки
async def check_followup(user_id: int):
    memory = sheet_memory.get_all_records()
    user = next((r for r in memory if str(r.get("id")) == str(user_id)), {})
    last = user.get("last_seen", "")
    has_application = any(row[2] == str(user_id) for row in sheet_app.get_all_values()[1:])
    if not has_application and last:
        try:
            last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M")
            if datetime.now(TZ) - last_dt > timedelta(hours=12):
                await bot.send_message(user_id, "👀 Я помню, мы общались, но ты не оставил заявку... Готова помочь в любой момент ✨")
        except:
            pass

# Запускаем бот
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
