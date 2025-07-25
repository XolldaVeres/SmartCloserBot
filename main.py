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
        "✨ Привет! Я — Элиан.\n"
        "Умная, стильная, и очень работящая ассистентка 🤖\n\n"
        "Я обрабатываю заявки, напоминаю клиентам, веду расписание, общаюсь как человек — и не прошу выходных.\n\n"
        "Уже приношу заявки для:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n\n"
        "📌 Нажми кнопку ниже и расскажи о себе ✍️"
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
@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer(
        "👋 <b>Привет!</b>\n"
        "Если тебе нужен Telegram-бот, который <b>реально работает</b> и <b>сам собирает клиентов</b> — вот 2 живых примера:\n\n"
        "🛋 <b>@SofaMasterBot</b> — бот для продажи диванов\n"
        "🚘 <b>@DetailingShowroomBot</b> — бот для авто-детейлинга\n"
        "🎀 <b>@SmartCloser15Bot</b> — <i>бот-презентация с ассистенткой Элиан</i>\n\n"
        "Они:\n"
        "✅ принимают заявки 24/7\n"
        "✅ сами подбирают время и не допускают пересечений\n"
        "✅ напоминают клиенту о визите\n"
        "✅ ведут расписание и чат\n"
        "✅ записывают всё в таблицу\n"
        "✅ отвечают на любые вопросы — прямо в чате (AI-ассистент внутри)\n\n"
        "📌 <i>Решают всё без участия человека — экономят тебе часы и нервы</i>\n\n"
        "💸 <b>Тарифы:</b>\n"
        "🔥 <b>STARTER — 30 000 ₽</b>\n• Приём заявок\n• AI-ответы\n• Таблица заявок\n\n"
        "🚀 <b>BUSINESS — 45 000 ₽</b>\n• Всё из Starter\n• Умное расписание + напоминания\n• Адаптация под нишу\n\n"
        "👑 <b>ULTIMATE — 75 000 ₽</b>\n• Всё из Business\n• Админ-панель\n• Оплата, CRM, доработка\n\n"
        "🔥 <b>АКЦИИ:</b>\n• Скидка до 75 000 ₽ первым 3 клиентам\n• –5 000 ₽ за каждого друга (до 10)\n• –3 000 ₽ с тегом в боте\n\n"
        "💬 Остались вопросы? Напиши ассистентке Элиан — @SmartCloser15Bot"
    )
    await callback.answer()

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут, герой? (например, Алексей)")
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
    await state.update_data(budget=msg.text)
    save_memory(msg.from_user.id, "budget", msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Оставь контакт — @юзернейм, телефон или почта, куда писать 💌")

@router.message(Form.contact)
async def process_contact(msg: Message, state: FSMContext):
    await state.update_data(contact=msg.text)
    save_memory(msg.from_user.id, "contact", msg.text)
    data = await state.get_data()
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    sheet_app.append_row([
        now, msg.from_user.full_name, msg.from_user.id,
        data.get("name"), data.get("niche"), data.get("goal"),
        data.get("traffic"), data.get("budget"), data.get("contact")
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
    await msg.answer("✨ Готово! Заявка записана — скоро свяжусь. Ты супер 😎")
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
        sheet_chat.append_row([datetime.now(TZ).strftime("%Y-%m-%d %H:%M"), name, str(msg.from_user.id), msg.text])
        for k, v in extract_fields_from_text(msg.text).items():
            save_memory(msg.from_user.id, k, v)
        await msg.answer(reply)
    except Exception as e:
        await msg.answer("⚠️ Ой, я заглючила на секунду — уже всё чиню 🙈")
        print("chat error:", e)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
