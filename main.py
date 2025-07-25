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
    [InlineKeyboardButton(text="✍️ Заявка", callback_data="start_form")],
    [InlineKeyboardButton(text="❓ Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я — Элиан, твой персональный AI‑ассистент по Telegram‑ботам. Я вдохновляю, мотивирую и поддерживаю.\n\n"
        "Мои коллеги уже собрали заявки и доверие в разных нишах:\n"
        "🛋 @SofaMasterBot — мебель\n"
        "🚘 @DetailingShowroomBot — детейлинг\n"
        "🎀 @SmartCloser15Bot — презентационный бот\n"
        "🎓 @santafe2025_bot — франшиза детского сада\n\n"
        "Я помогу тебе автоматизировать продажи, поддержку и презентации — 24/7, как надёжный сотрудник.\n\n"
        "Просто нажми кнопку ниже — и расскажи мне о своём бизнесе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery):
    text = (
        "💰 <b>Тарифы на Telegram‑ботов</b>\n\n"
        "Выбери пакет, который подходит именно тебе:\n\n"
        "<b>🔹 1. Базовый — от 20 000 ₽</b>\n"
        "• приём заявок, AI‑ответы, таблица заявок\n\n"
        "<b>🟢 2. Стандарт — от 50 000 ₽</b>\n"
        "• + расписание, напоминания, адаптация под нишу\n\n"
        "<b>⭐ 3. Премиум — от 80 000 ₽</b>\n"
        "• полный автомат, дизайн, админ‑панель, оплата, CRM, интеграции\n\n"
        "Хочешь дешевле? Вариант <b>Базовый</b> под минимальный бюджет.\n"
        "Или дороже? Я подберу под самые амбициозные цели.\n"
        "Не знаешь, что выбрать — напиши мне бюджет, и я подскажу лично.\n\n"
        "💥 Первым 3 клиентам — скидка до 75 000 ₽ (вместо 150 000).\n"
        "🤝 Приведи клиента — получи бонус до 5 000 ₽.\n"
        "🎁 Маленькая вставка рекламы в бота — ещё −3 000 ₽.\n\n"
        "Хочешь рассчитать сразу? Напиши — и я подберу идеальный пакет под твой бизнес и бюджет."
    )
    await callback.message.answer(text)

@router.callback_query(F.data == "use_cases")
async def show_use_cases(callback: CallbackQuery):
    text = (
        "📍 <b>Где применяются Telegram‑боты</b>\n\n"
        "🔹 Авто‑детейлинг\n"
        "🔹 Продажа мебели и диванов\n"
        "🔹 Детские центры и садики\n"
        "🔹 Салоны красоты, барбершопы\n"
        "🔹 Онлайн‑курсы, школы и репетиторы\n"
        "🔹 Коучи, психологи, консультанты\n"
        "🔹 Фотографы, свадебные агентства\n"
        "🔹 СТО, ремонт техники, шиномонтаж\n"
        "🔹 Маркетинг‑агентства, SMM, соцсети\n"
        "🔹 Продажи в Instagram, мессенджерах\n"
        "🔹 Юридические и финансовые услуги\n"
        "🔹 Медицинские записи, клиники\n"
        "🔹 Серwisные услуги, массаж, уход\n"
        "🔹 Бизнес‑ассистенты, поддержка\n"
        "🔹 Фриланс‑профи и онлайн‑услуги\n\n"
        "🔥 Бот подстраивается под твою нишу: в речи, логике, предложениях.\n"
        "Пиши — и я настрою всё под твой бизнес 💡"
    )
    await callback.message.answer(text)

@router.callback_query(F.data == "feedback")
async def feedback_callback(callback: CallbackQuery):
    files = ["images/reviews/phot1.jpg","images/reviews/phot2.jpg","images/reviews/phot3.jpg"]
    for f in files:
        await callback.message.answer_photo(FSInputFile(f))
    await callback.message.answer("🧾 Вот отзывы от моих клиентов — они уже получили заявки и рост продаж!")

@router.callback_query(F.data == "start_form")
async def cmd_start_form(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await Form.name.set()
    await callback.message.answer("✍️ Как тебя зовут? (например: Меня зовут Ольга)")

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext, state_data: FSMContext):
    save_memory(msg.from_user.id, "name", msg.text)
    await state.update_data(name=msg.text)
    await Form.next()
    await msg.answer("📌 В какой нише ты работаешь? (например: детейлинг, фитнес, репетитор)")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.update_data(niche=msg.text)
    await Form.next()
    await msg.answer("🎯 Какая твоя цель с ботом? (например: получать 10 заявок в день)")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.update_data(goal=msg.text)
    await Form.next()
    await msg.answer("🪙 Какой у тебя бюджет? (например: 30 К, 50000, 70к и т.п.)")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    # нормализация бюджета
    budget_text = msg.text.lower().replace(" ", "").replace("k","000")
    save_memory(msg.from_user.id, "budget", budget_text)
    await state.update_data(budget=budget_text)
    await Form.next()
    await msg.answer("📞 Оставь контакт (телефон или @username), чтобы я могла записать заявку")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "contact", msg.text)
    await state.update_data(contact=msg.text)
    data = await state.get_data()
    save_chat_message(msg.from_user.id, data.get("name",""), f"Заявка: {data}")
    sheet_app.append_row([msg.from_user.id, data.get("name",""), data.get("niche",""),
                          data.get("goal",""), data.get("traffic",""),
                          data.get("budget",""), data.get("contact","")])
    await state.clear()
    await msg.answer("✅ Заявка принята! Я с тобой свяжусь и подберу лучший вариант 👍")

@router.callback_query(F.data == "faq")
async def faq_entry(callback: CallbackQuery):
    await callback.message.answer("❓ Задай любой вопрос — я отвечу — про тарифы, сроки, выгоды и т.п. Просто напиши.")

@router.message(lambda msg: msg.text and msg.text.lower().strip() not in ("",))
async def free_chat(msg: Message):
    try:
        memory = get_memory(msg.from_user.id)
        name = memory.get("name", "")
        context = f"Имя: {name}, Ниша: {memory.get('niche')}, Цель: {memory.get('goal')}, Бюджет: {memory.get('budget')}"
        prompt = [
            {"role": "system", "content": (
                "Ты — AI‑ассистентка Элиан. Яркая, харизматичная, вдохновляющая. "
                "Мотивируешь клиента к решению, восхищаешься его бизнесом. "
                "Умеешь гибко подбирать тариф под бюджет и цель. "
                "Понимаешь такие слова, как 30К = 30 000 ₽. "
                "Цель — дать полезный, ясный и мотивирующий ответ. "
                "Используй контекст: " + context)},
            {"role": "user", "content": msg.text}
        ]
        save_chat_message(msg.from_user.id, name, msg.text)
        extracted = extract_fields_from_text(msg.text)
        for k,v in extracted.items():
            save_memory(msg.from_user.id, k, v)
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.9)
        answer = r.choices[0].message.content
        await msg.answer(answer)
    except Exception as e:
        await msg.answer("⚠️ Упс, что-то пошло не так. Попробуй позже 😉")
        print("free_chat error:", e)

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id","name","niche","goal","traffic","budget","contact"]
            sheet_memory.append_row(headers)
            headers = sheet_memory.row_values(1)
        if field not in headers:
            headers.append(field)
            sheet_memory.update("A1", [headers])
        idx = headers.index(field) + 1
        records = sheet_memory.get_all_records()
        found = False
        for i, row in enumerate(records, start=2):
            if str(row.get("id")) == str(user_id):
                values = sheet_memory.row_values(i)
                if len(values) < len(headers):
                    values += [""] * (len(headers) - len(values))
                values[idx‑1] = value
                sheet_memory.update(f"A{i}", [values])
                found = True
                break
        if not found:
            new = {h: (value if h==field else "") for h in headers}
            new["id"] = user_id
            sheet_memory.append_row([new.get(h,"") for h in headers])
    except Exception as e:
        print("save_memory error:", e)

def get_memory(user_id: int):
    try:
        for row in sheet_memory.get_all_records():
            if str(row.get("id"))==str(user_id):
                return row
    except:
        pass
    return {}

def save_chat_message(user_id: int, name: str, text: str):
    ts = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_chat.append_row([ts, name, str(user_id), text])

def extract_fields_from_text(text: str):
    res = {}
    patterns = {
        "name": r"(меня зовут|я)\s+([А-ЯЁA-Z][а-яёa-z]+)",
        "budget": r"(\d{2,5})\s*(к|к₽|₽|руб|р)",
        "niche": r"(занимаюсь|я из|мы)\s+([\w\s]+)"
    }
    for k,p in patterns.items():
        m = re.search(p, text, re.IGNORECASE)
        if m:
            val = m.group(1) if k=="budget" else m.group(2)
            if k=="budget":
                num = re.sub(r"\D", "", m.group(0))
                val = num+"000" if "k" in m.group(0).lower() else num
            res[k]=val.strip()
    return res

async def main():
    await dp.start_polling(bot)

if __name__=="__main__":
    asyncio.run(main())
