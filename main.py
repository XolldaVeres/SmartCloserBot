import os, json, asyncio, re, logging
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
import gspread, pytz
import dateparser
from openai import OpenAI

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    logging.error("❌ Отсутствуют переменные окружения в .env")
    raise ValueError("⚠️ Заполни все переменные: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

oai = OpenAI(api_key=OPENAI_API_KEY)

client_gs = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = client_gs.open_by_url(GOOGLE_SHEET_URL)
sheet_data = sheet.worksheet("Общая")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Vladivostok")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()
    booking = State()

main_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="📅 Записаться", callback_data="start_booking")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

def now_str():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M")

def find_row(sheet_ws, col_index, value):
    data = sheet_ws.col_values(col_index)
    for i, v in enumerate(data, start=1):
        if str(v) == str(value):
            return i
    return None

def get_headers():
    # full_name остаётся для совместимости, мы его не трогаем
    return ["id","full_name","name","niche","goal","traffic","budget","contact","booking_date","has_applied","created_at","updated_at"]

def get_user_record(user_id: int) -> dict:
    try:
        records = sheet_data.get_all_records()
        for row in records:
            if str(row.get("id")) == str(user_id):
                return row
    except Exception as e:
        logging.error("get_user_record error: %s", e)
    return {}

def update_user_data_force(user_id: int, data: dict):
    """Анкета: перезаписывает факты"""
    try:
        headers = sheet_data.row_values(1)
        if not headers:
            headers = get_headers()
            sheet_data.insert_row(headers, 1)
        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            while len(row) < len(headers): row.append("")
            for k, v in data.items():
                if k in headers:
                    row[headers.index(k)] = v
            row[headers.index("updated_at")] = now_str()
            sheet_data.update(range_name=f"A{row_index}", values=[row])
        else:
            new_row = ["" for _ in headers]
            new_row[headers.index("id")] = str(user_id)
            # full_name не пишем
            new_row[headers.index("created_at")] = now_str()
            new_row[headers.index("updated_at")] = now_str()
            for k, v in data.items():
                if k in headers:
                    new_row[headers.index(k)] = v
            sheet_data.append_row(new_row)
    except Exception as e:
        logging.error("update_user_data_force error: %s", e)

def update_user_data_fill_empty(user_id: int, data: dict):
    """Чат: дополняем только пустые поля, не затираем введённое в анкете"""
    try:
        headers = sheet_data.row_values(1)
        if not headers:
            headers = get_headers()
            sheet_data.insert_row(headers, 1)
        row_index = find_row(sheet_data, 1, user_id)
        if row_index:
            row = sheet_data.row_values(row_index)
            while len(row) < len(headers): row.append("")
            changed = False
            for k, v in data.items():
                if k in headers and v and (not row[headers.index(k)]):
                    row[headers.index(k)] = v
                    changed = True
            if changed:
                row[headers.index("updated_at")] = now_str()
                sheet_data.update(range_name=f"A{row_index}", values=[row])
        else:
            new_row = ["" for _ in headers]
            new_row[headers.index("id")] = str(user_id)
            new_row[headers.index("created_at")] = now_str()
            new_row[headers.index("updated_at")] = now_str()
            for k, v in data.items():
                if k in headers:
                    new_row[headers.index(k)] = v
            sheet_data.append_row(new_row)
    except Exception as e:
        logging.error("update_user_data_fill_empty error: %s", e)

def extract_fields_from_text(text: str) -> dict:
    result = {}
    patterns = {
        "name": r"(?:меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(?:я из|у меня|занимаюсь|мы —)\s+([\w\s\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,40}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(?:до|в районе|около|бюджет)\s*(\d{2,7})",
        "contact": r"@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    }
    for key, pattern in patterns.items():
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            result[key] = (m.group(1) if key in ("name","budget") else m.group(0)).strip()
    return result

def save_chat_message(user_id: int, name: str, role: str, text: str):
    try:
        sheet_chat.append_row([now_str(), name, str(user_id), role, text])
    except Exception as e:
        logging.error("save_chat_message error: %s", e)

def get_chat_history(user_id: int, limit=20):
    try:
        rows = sheet_chat.get_all_values()[1:]
        user_rows = [r for r in rows if r[2] == str(user_id)]
        return [{"role": r[3], "content": r[4]} for r in user_rows[-limit*2:] if r[3] in ("user", "assistant")]
    except Exception as e:
        logging.error("get_chat_history error: %s", e)
        return []

def get_known_name(user_id:int, fallback:str)->str:
    rec = get_user_record(user_id)
    return rec.get("name") or fallback
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    photo_path = "images/photo3.jpg"
    if not os.path.exists(photo_path):
        fallback = "images/photo2.jpg"
        photo_path = fallback if os.path.exists(fallback) else None

    caption = (
        "💎 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Вот 5 живых примеров, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n"
        "💇 @DariaHairProBot — бьюти-мастер и онлайн-запись\n\n"
        "📌 Что делают боты:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Нажми кнопку ниже и расскажи о себе ✍️"
    )
    if photo_path:
        await msg.answer_photo(FSInputFile(photo_path), caption=caption, reply_markup=main_keyboard)
    else:
        await msg.answer(caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    media = []
    for i in range(1, 7):
        p = f"images/reviews/rev{i}.jpg"
        if os.path.exists(p):
            media.append(InputMediaPhoto(media=FSInputFile(p)))
    if media:
        await call.message.answer_media_group(media)
        await call.message.answer("📸 Это реальные отзывы клиентов. Хочешь так же — жми «✍️ Оставить заявку».")
    else:
        await call.message.answer("⚠️ Не нашёл отзывы. Проверь images/reviews/rev1..rev6.jpg")

@router.callback_query(F.data == "use_cases")
async def use_cases(call: CallbackQuery):
    text = (
        "📍 <b>Где применяются боты и почему важно не тянуть?</b>\n\n"
        "🏥 Клиники • 💇 Салоны • ✍️ Репетиторы • 🚘 Автосервисы • 🛋 Мебельные студии • 🧰 Ремонт • 🏠 Недвижимость • 📦 Маркетплейсы\n"
        "🎓 Онлайн-школы • 🧘 Фитнес/йога • 🎤 Ивент • ✒️ Тату/ПМ • 💼 Консалтинг • 📣 Реклама • ⚖️ Юристы • 🐾 Ветклиники\n"
        "📚 Курсы/наставники • ☕ Кофейни/пекарни • 🛠 СТО/шиномонтаж • 🧴 Косметологи и др.\n\n"
        "⚡ <b>Факты:</b>\n• Студия мебели — 34 заявки за 2 недели\n• Бьюти-мастер закрыл месяц расписания\n• Автосервис сократил переписку на 70%\n\n"
        "⏳ Пока ты думаешь — конкуренты уже автоматизируют заявки. Жми «✍️ Оставить заявку» — запустим твоего ассистента."
    )
    await call.message.answer(text)

@router.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    text = (
        "💰 <b>Тарифы и что входит</b>\n\n"
        "🔸 <b>LITE — от 15 000 ₽</b>\n• Заявки • Память • Отзывы • «Где применяется»\n• Таблицы Google, быстрая кастомизация\n\n"
        "🔹 <b>STARTER — от 30 000 ₽</b>\n• Всё из LITE + AI-диалог\n• Извлечение фактов из чата, ответ «Кто я?»\n\n"
        "🔶 <b>BUSINESS — от 50 000 ₽</b>\n• Онлайн-запись + лимиты и напоминания\n• Больше аналитики в таблицах\n\n"
        "🟣 <b>PRO — от 75 000 ₽</b>\n• Интеграции (CRM/оплаты), мини-админка, сегменты\n• Сложные сценарии, A/B-скрипты\n\n"
        "🏆 <b>ULTIMATE — от 100 000 ₽</b>\n• Бот-продавец: автоворонки, рассылки, доп. лид-магниты\n• Полная адаптация под нишу\n\n"
        "💬 Есть другой бюджет? Напиши — подстроимся под задачу."
    )
    await call.message.answer(text)

@router.callback_query(F.data == "start_form")
async def callback_start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("✍️ Как тебя зовут? (именно так буду обращаться)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    update_user_data_force(msg.from_user.id, {"name": msg.text})
    await msg.answer("🔎 Какая у тебя ниша?")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    update_user_data_force(msg.from_user.id, {"niche": msg.text})
    await msg.answer("🎯 Какая цель у тебя?")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    update_user_data_force(msg.from_user.id, {"goal": msg.text})
    await msg.answer("🚀 Откуда трафик?")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def form_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    update_user_data_force(msg.from_user.id, {"traffic": msg.text})
    await msg.answer("💸 Какой бюджет?")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    update_user_data_force(msg.from_user.id, {"budget": msg.text})
    await msg.answer("📲 Контакт (номер, ник или почта)?")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    # финал анкеты — сохраняем и шлём владельцу структуру заявки
    update_user_data_force(msg.from_user.id, {
        "contact": msg.text,
        "has_applied": "✅"
    })
    rec = get_user_record(msg.from_user.id)
    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {rec.get('name','—')}\n"
        f"🏷 Ниша: {rec.get('niche','—')}\n"
        f"🎯 Цель: {rec.get('goal','—')}\n"
        f"📲 Трафик: {rec.get('traffic','—')}\n"
        f"💰 Бюджет: {rec.get('budget','—')}\n"
        f"📞 Контакт: {rec.get('contact','—')}\n"
        f"🆔 User ID: <code>{msg.from_user.id}</code>"
    )
    try:
        await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.error("send owner message error: %s", e)

    await msg.answer("✅ Спасибо! Заявка сохранена. Если хочешь — можешь сразу «📅 Записаться».")
    await state.clear()

@router.callback_query(F.data == "start_booking")
async def start_booking(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📅 Напиши дату и время (например: «завтра 15:00» или «5 сентября 10:30»)")
    await state.set_state(Form.booking)

@router.message(Form.booking)
async def booking_step(msg: Message, state: FSMContext):
    dt = dateparser.parse(msg.text, languages=["ru"])
    if not dt:
        await msg.answer("⛔ Не понял дату. Пример: «понедельник 18:00» или «5 сентября 10:30».")
        return
    update_user_data_force(msg.from_user.id, {"booking_date": dt.strftime("%Y-%m-%d %H:%M")})
    await msg.answer("✅ Записал! Ближе к дате напомню.")
    await state.clear()

@router.message()
async def free_chat(msg: Message):
    user_id = msg.from_user.id
    name_known = get_known_name(user_id, msg.from_user.first_name)
    text = msg.text or ""
    save_chat_message(user_id, name_known, "user", text)

    # Чат только дополняет пустые поля
    extracted = extract_fields_from_text(text)
    if extracted:
        update_user_data_fill_empty(user_id, extracted)

    # Системный промпт: используем только поле name для обращения
    rec = get_user_record(user_id)
    name_for_ai = rec.get("name") or msg.from_user.first_name
    facts = {k: rec.get(k, "") for k in ("name","niche","goal","traffic","budget","contact","booking_date")}
    system = {
        "role": "system",
        "content": (
            "Ты — Telegram-ассистентка Элиан. Отвечай кратко, тепло и по делу. "
            f"Если в памяти есть name, обращайся по нему: '{name_for_ai}'. "
            "Не используй username или full_name. Если человек готов — предложи «✍️ Оставить заявку» или «📅 Записаться». "
            f"Известные факты: {facts}"
        )
    }
    messages = [system] + get_chat_history(user_id) + [{"role":"user","content":text}]
    try:
        r = oai.chat.completions.create(model="gpt-3.5-turbo", messages=messages, temperature=0.8)
        reply = r.choices[0].message.content.strip()
    except Exception as e:
        logging.error("OpenAI error: %s", e)
        reply = "⚠️ Сейчас я немного перегружена. Давай повторим позже?"

    save_chat_message(user_id, name_known, "assistant", reply)
    await msg.answer(reply)

@router.message(Command("debug"))
async def debug_handler(msg: Message, state: FSMContext):
    record = get_user_record(msg.from_user.id)
    session = await state.get_data()
    await msg.answer(f"🧠 Память (Общая):\n{record}\n\n🧩 FSM:\n{session}")

@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Ок, сессию обнулила. Можно начать заново!")

async def main():
    logging.info("🚀 Бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
