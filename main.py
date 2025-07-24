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

# Далее следует основной код логики (обработчики, функции, etc.)
# Продолжу по кускам или вставлю дальше всё целиком, как скажешь 🙃
# Обработчик команды /start
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "🔹 Привет, солнце 🌞\n\n"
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

# Хендлер запуска формы заявки
@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("😉 Ну что, начнём! Как тебя зовут, герой? (например, Алексей)")
    await callback.answer()

# Пошаговая форма заявки:
@router.message(Form.name)
async def process_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    save_memory(msg.from_user.id, "name", msg.text)
    await state.set_state(Form.niche)
    await msg.answer("🛠 А чем ты занимаешься? (например: делаю сайты, коучу людей, чиню брови)")
@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    if get_today_count() >= 3:
        await callback.message.answer("📅 Сегодня лимит в 3 клиента уже исчерпан. Можем записать тебя на завтра ✨")
        return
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
    schedule_followup(msg.from_user.id, data.get("contact"))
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
@router.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer(
        "📍 Где мои клоны уже работают:\n\n"
        "• студии мебели и диванов 🛋\n"
        "• авто-детейлинг и СТО 🚘\n"
        "• частные клиники и стоматологии 🦷\n"
        "• салоны красоты и студии бровей 💅\n"
        "• детские сады и репетиторы 👶\n"
        "• коучи и психологи 📚\n"
        "• фотографы, монтажёры, сммщики 📸\n"
        "• клининг, ремонт, строительство 🔧\n"
        "• онлайн-курсы, марафоны, мероприятия 🎓\n"
        "• и ещё 50+ ниш — вплоть до пекарен 🍰"
    )
    await callback.answer()

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    try:
        files = sorted([
            f for f in listdir("images/reviews")
            if isfile(join("images/reviews", f)) and f.lower().endswith((".jpg", ".jpeg", ".png"))
        ])
        album = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{name}")) for name in files]
        if album:
            await callback.message.answer("🧾 Вот реальные отзывы клиентов ❤️")
            await callback.message.answer_media_group(media=album)
        else:
            await callback.message.answer("Папка с отзывами пуста. Добавь картинки в images/reviews/ 🗂")
    except Exception as e:
        print("Ошибка отзывов:", e)
        await callback.message.answer("⚠️ Отзывы пока не загрузились.")
    await callback.answer()

@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer(
        "💰 <b>Тарифы на готовых ассистентов</b> 🧠🤖\n\n"
        "🛋 <b>@SofaMasterBot</b> — продажи диванов\n"
        "🚘 <b>@DetailingShowroomBot</b> — авто-детейлинг\n"
        "🎀 <b>@SmartCloser15Bot</b> — презентационный бот\n\n"
        "📌 Возможности:\n"
        "• Общается вместо тебя 24/7 🕒\n"
        "• Ведёт расписание, исключает пересечения 📆\n"
        "• Принимает заявки и напоминает клиентам ✍️🔔\n"
        "• Отвечает на вопросы как человек 💬\n\n"
        "<b>Тарифы:</b>\n"
        "⭐ <b>STARTER — 30 000 ₽</b>\n• Приём заявок, AI-ответы, Таблица\n\n"
        "🚀 <b>BUSINESS — 45 000 ₽</b>\n• + расписание, напоминания, адаптация\n\n"
        "👑 <b>ULTIMATE — 75 000 ₽</b>\n• + админка, CRM, доработки\n\n"
        "🔥 Скидка первым клиентам до 75 000 ₽!\n"
        "📩 Просто нажми «Оставить заявку» ниже 👇"
    )
    await callback.answer()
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

def save_memory(user_id, key, value):
    rows = sheet_memory.get_all_records()
    found = False
    for i, r in enumerate(rows):
        if str(r.get("id")) == str(user_id):
            sheet_memory.update_cell(i + 2, list(r.keys()).index(key) + 1, value)
            found = True
            break
    if not found:
        sheet_memory.append_row([user_id if k == "id" else (value if k == key else "") for k in rows[0].keys()])

def extract_fields_from_text(text):
    fields = {}
    if "@" in text:
        fields["contact"] = text
    if "трафик" in text.lower():
        fields["traffic"] = text
    if any(x in text.lower() for x in ["сайт", "курсы", "инфо", "услуги", "коуч"]):
        fields["niche"] = text
    return fields

def get_today_count():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    rows = sheet_app.get_all_values()
    return sum(1 for row in rows if row and row[0].startswith(today))

def schedule_followup(user_id, contact):
    now = datetime.now(TZ)
    sheet_schedule.append_row([
        (now + timedelta(hours=6)).strftime("%Y-%m-%d"), user_id, contact, "followup_1"
    ])
    sheet_schedule.append_row([
        (now + timedelta(days=1)).strftime("%Y-%m-%d"), user_id, contact, "followup_2"
    ])

async def followup_checker():
    while True:
        now = datetime.now(TZ).strftime("%Y-%m-%d")
        recs = sheet_schedule.get_all_records()
        for r in recs:
            if r.get("date") == now:
                user_id = r.get("user_id")
                contact = r.get("contact")
                reason = r.get("reason")
                try:
                    text = "✨ Приветик! Просто хотела напомнить, что я всё ещё с тобой и готова помочь — не теряйся 💌" if reason == "followup_1" else "⏰ Элиан напоминает: ты мне нужен 💕 Если ещё актуально — я на связи ✨"
                    await bot.send_message(user_id, text)
                except Exception as e:
                    print("followup error:", e)
        await asyncio.sleep(3600 * 6)

async def main():
    asyncio.create_task(followup_checker())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
