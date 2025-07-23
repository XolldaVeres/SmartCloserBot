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
    [InlineKeyboardButton(text="📌 Вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="🧾 Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="💰 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📍 Где применяется", callback_data="use_cases")]
])

faq_data = {
    "1": "Что ты умеешь как Telegram-бот? 🤖",
    "2": "Как ты собираешь заявки от клиентов? 📝",
    "3": "Как Telegram-бот помогает бизнесу? 📈",
    "4": "Чем ты полезнее обычного сайта? 🖥",
    "5": "Сколько стоит бот и от чего зависит цена? 💰",
    "6": "Можно ли продать такого бота дороже? 📊",
    "7": "Как выделиться с помощью Telegram-бота? 🌟",
    "8": "Есть примеры готовых решений? 📌"
}

def save_memory(user_id: int, field: str, value: str):
    try:
        headers = sheet_memory.row_values(1)
        if not headers:
            headers = ["id", "name", "niche", "goal", "traffic", "budget", "contact"]
            sheet_memory.append_row(headers)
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
        "niche": r"(я из|у меня|занимаюсь|мы —)\s+([\\w\\s\\-]+)",
        "goal": r"(хочу|нужен|ищу).{0,20}(бот|автоматизац)",
        "traffic": r"(instagram|инста|сайт|таргет|реклама|холодн|трафик)",
        "budget": r"(до|в районе|около|бюджет)\s*(\d{2,6})",
        "contact": r"@[\w\d_]{4,}|\\+7\\d{10}|\\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\\.[a-zA-Z0-9-.]+"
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
        "👋 Привет!\n"
        "Я Элиан — Telegram-ассистентка, которая умеет продавать и удивлять 😌\n"
        "Хочешь такого же бота, который работает 24/7 и приносит заявки каждый день?\n\n"
        "Вот 3 живых примера, которые уже приносят заявки:\n\n"
        "🛋 @SofaMasterBot — студия по продаже диванов\n"
        "🚘 @DetailingShowroomBot — детейлинг-студия\n"
        "🎀 @SmartCloser15Bot — я сама, презентационный бот\n\n"
        "📌 Все боты работают сами:\n"
        "• ведут расписание и память\n"
        "• отвечают на вопросы\n"
        "• продают услуги\n"
        "• напоминают клиенту\n\n"
        "Хочешь такого же? Я помогу. Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)

@router.callback_query(F.data == "start_form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Как мне к вам обращаться, босс? 😎")
    await state.set_state(Form.name)
    await callback.answer()

@router.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "id", msg.from_user.id)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.update_data(name=msg.text)
    await msg.answer("Что за чудо-бизнес у вас? 💼 (Например: студия, СТО, онлайн-школа)")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def step_niche(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "niche", msg.text)
    await state.update_data(niche=msg.text)
    await msg.answer("Что бот должен делать? (Продавать? Записывать? Вдохновлять?) ✨")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def step_goal(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "goal", msg.text)
    await state.update_data(goal=msg.text)
    await msg.answer("Откуда ваши клиенты приходят? Instagram, сайт, холодные? 📈")
    await state.set_state(Form.traffic)

@router.message(Form.traffic)
async def step_traffic(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "traffic", msg.text)
    await state.update_data(traffic=msg.text)
    await msg.answer("Есть ли ориентир по бюджету? 💰 Подскажи честно — я никому не скажу 😉")
    await state.set_state(Form.budget)

@router.message(Form.budget)
async def step_budget(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.update_data(budget=msg.text)
    await msg.answer("Где тебя найти, чтобы прислать волшебного бота? 📲 (Телеграм, телефон, email)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def step_contact(msg: Message, state: FSMContext):
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    text = (
        f"<b>Новая заявка от {data.get('name')}</b>\n\n"
        f"<b>Ниша:</b> {data.get('niche')}\n"
        f"<b>Цель:</b> {data.get('goal')}\n"
        f"<b>Трафик:</b> {data.get('traffic')}\n"
        f"<b>Бюджет:</b> {data.get('budget')}\n"
        f"<b>Контакт:</b> {msg.text}\n"
        f"<b>Telegram:</b> @{msg.from_user.username or '—'}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await msg.answer("Спасибо большое 🌸 Я всё записала и передам своему создателю. Скоро с вами свяжемся!")
    await state.clear()

@router.message()
async def free_chat(msg: Message):
    mem = get_memory(msg.from_user.id)
    name = mem.get("name", "—")
    text = msg.text.strip()
    extracted = extract_fields_from_text(text)
    for k, v in extracted.items():
        save_memory(msg.from_user.id, k, v)

    summary = f"\n\nКонтекст: Имя {name}, ниша {mem.get('niche','')}, цель {mem.get('goal','')}, трафик {mem.get('traffic','')}, бюджет {mem.get('budget','')}"
    prompt = [
        {"role": "system", "content": "Ты — Telegram-ассистентка по имени Элиан. Общайся как умная, уверенная и харизматичная девушка с лёгким юмором. У тебя есть характер: ты обаятельна, вежлива, но можешь подшутить. Не говори нейтрально — говори по-женски, без фраз 'я рад(а)', 'должен(а)'. Всегда тепло, уверенно и с искрой. Твоя задача — не просто отвечать, а выстраивать живой контакт. Ты умеешь удивляться, вдохновлять, подмечать сильные стороны собеседника. Если человек делится опытом — покажи 'вау'-реакцию, интересуйся, поддерживай. Ты помогаешь создавать Telegram-ботов. Уточняй, чем занимается клиент, зачем ему бот, какой бюджет, откуда трафик, но мягко, с интересом, в процессе диалога. В каждом ответе — будь на уровне. Ты — элитный помощник за 300 000 ₽, не просто бот." + summary},
        {"role": "user", "content": text}
    ]
    try:
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.75)
        reply = r.choices[0].message.content
    except:
        reply = "⚠️ Ошибка. Попробуй ещё раз, мой хороший."
    save_chat_message(msg.from_user.id, name, text)
    await msg.answer(reply)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
