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
sheet_app = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Заявки")
sheet_memory = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Память")
sheet_schedule = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Расписание")
sheet_chat = client.open_by_url(GOOGLE_SHEET_URL).worksheet("Чат")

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
    # (то же, без изменений)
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

def extract_fields_from_text(text: str) -> dict:
    # (без изменений)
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

def get_today_count():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    rec = sheet_app.get_all_records()
    return sum(1 for r in rec if r.get("timestamp", "").startswith(today))

def schedule_followup(user_id: int, contact: str):
    now = datetime.now(TZ)
    for days in [1, 3]:
        dt = (now + timedelta(days=days)).strftime("%Y-%m-%d")
        sheet_schedule.append_row([dt, user_id, contact, f"followup_{days}"])

@router.message(Command("start"))
async def start_handler(msg: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
        "Я не просто Telegram-бот. Я — твой будущий отдел продаж, поддержки и презентации, работающий 24/7 без усталости.\n\n"
        "Мои коллеги уже приносят заявки для студий, детских садов и автосервисов. Они ведут клиентов, продают услуги, фиксируют контакты и даже строят доверие.\n\n"
        "Вот 4 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — авто-детейлинг-студия\n"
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
        # ...
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    # … (без изменений)

@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    # … (без изменений)

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    if get_today_count() >= 3:
        await callback.message.answer("Ой, сегодня уже 3 заявки — предлагаю перенести на завтра или послезавтра 😊")
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Завтра", callback_data="delay_1")],
            [InlineKeyboardButton(text="Послезавтра", callback_data="delay_2")]
        ])
        await callback.message.answer("Когда тебе удобнее?", reply_markup=keyboard)
        await callback.answer()
        return
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут, герой? (например, Алексей)")
    await callback.answer()

@router.callback_query(F.data.startswith("delay_"))
async def delay_handler(callback: CallbackQuery, state: FSMContext):
    days = int(callback.data.split("_")[1])
    date = (datetime.now(TZ) + timedelta(days=days)).strftime("%Y-%m-%d")
    await state.update_data(preferred_date=date)
    await state.set_state(Form.name)
    await callback.message.answer(f"Окей, тогда планируем на {date}. Как тебя зовут, герой? 😉")
    await callback.answer()

@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 А чем ты занимаешься? (например: делаю сайты, коучу людей, чиню брови)")

@router.message(Form.niche)
async def process_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Что бы ты хотел доверить мне? (например: заявки, расписание, чат)")

@router.message(Form.goal)
async def process_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("📣 Где ты ловишь клиентов? (инстаграм, сарафан, сайт?)")

@router.message(Form.traffic)
async def process_traffic(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой бюджет примерно планируешь? (30к, до 50к, по любви?)")

@router.message(Form.budget)
async def process_budget(msg: Message, state: FSMContext):
    text = msg.text.strip()
    await state.update_data(budget=text)
    save_memory(msg.from_user.id, "budget", text)
    # тариф по бюджету
    b = re.search(r"(\d+)", text)
    tarif = "по договорённости"
    if b:
        val = int(b.group(1))
        if val <= 30000:
            tarif = "STARTER"
        elif val <= 45000:
            tarif = "BUSINESS"
        else:
            tarif = "ULTIMATE"
    await msg.answer(f"Твой бюджет ближе всего к тарифу <b>{tarif}</b>. Тебе пойдёт 😏")
    await state.set_state(Form.contact)
    await msg.answer("📞 Оставь контакт — @юзернейм, телефон или почта, куда писать 💌")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    contact = msg.text.strip()
    # фильтрация
    if not re.search(r"(@[\w\d_]{4,}|\+7\d{10}|\d{10}|[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+)", contact):
        await msg.answer("Хмм, у меня нет контакта 😘 Повтори, пожалуйста: @юзернейм, телефон или почта")
        return
    await state.update_data(contact=contact)
    save_memory(msg.from_user.id, "contact", contact)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    preferred = data.get("preferred_date") or now[:10]
    sheet_app.append_row([now, preferred, msg.from_user.full_name, msg.from_user.id,
                          data.get("name"), data.get("niche"), data.get("goal"),
                          data.get("traffic"), data.get("budget"), data.get("contact")])
    await bot.send_message(
        OWNER_ID,
        f"📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🏷 Ниша: {data.get('niche')}\n"
        f"🎯 Цель: {data.get('goal')}\n"
        f"🚀 Трафик: {data.get('traffic')}\n"
        f"💰 Бюджет: {data.get('budget')}\n"
        f"📞 Контакт: {data.get('contact')}\n"
        f"📅 Дата: {preferred}\n"
        f"🕒 Время: {now}"
    )
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь. Ты просто огонь 😎")
    schedule_followup(msg.from_user.id, contact)
    await state.clear()

@router.message()
async def free_chat(msg: Message):
    memory = sheet_memory.get_all_records()
    context = next((row for row in memory if str(row.get("id")) == str(msg.from_user.id)), {})
    name = context.get("name", "")
    info = f"Имя: {name}, Ниша: {context.get('niche')}, Цель: {context.get('goal')}, Трафик: {context.get('traffic')}, Бюджет: {context.get('budget')}"
    prompt = [
        {"role": "system", "content": (
            "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная, игривая и заботливая девушка, "
            "которая ведёт клиента легко, тепло и с юмором. Ты не говоришь как бот, ты флиртуешь в меру и создаёшь настроение ✨. "
            f"У тебя уже есть информация: {info}"
        )},
        {"role": "user", "content": msg.text}
    ]
    try:
        openai_response = openai.chat.completions.create(
            model="gpt-4",
            messages=prompt,
            temperature=0.88
        )
        reply = openai_response.choices[0].message.content
        sheet_chat.append_row([
            datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
            name, str(msg.from_user.id), msg.text
        ])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        await msg.answer("⚠️ Ой, я заглючила на секунду — уже всё чиню 🙈")
        print("chat error:", e)

async def followup_checker():
    while True:
        now = datetime.now(TZ).strftime("%Y-%m-%d")
        recs = sheet_schedule.get_all_records()
        for r in recs:
            if r.get("date") == now:
                user_id = r.get("user_id")
                contact = r.get("contact")
                reason = r.get("reason")
                await bot.send_message(user_id, f"Приветик! Я тут, не потерялась 😘 Напоминаю...")  # кастом по reason
                # можно удалить строку или пометить отправленной
        await asyncio.sleep(3600 * 6)

async def main():
    asyncio.create_task(followup_checker())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
