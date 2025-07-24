import os, json, asyncio, re
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    InputMediaPhoto
)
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

@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    folder_path = "images/reviews"
    files = [f for f in os.listdir(folder_path) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    album = [
        InputMediaPhoto(media=FSInputFile(os.path.join(folder_path, file)))
        for file in files
    ]
    if album:
        await callback.message.answer("📋 Вот реальные отзывы клиентов:")
        await callback.message.answer_media_group(media=album)
    else:
        await callback.message.answer("Пока отзывов нет — скоро будут!")
    await callback.answer()

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "✨ Привет! Я — Элиан.\n"
        "Умная, стильная, и очень работящая ассистентка 🤖\n\n"
        "Я обрабатываю заявки, напоминаю клиентам, веду расписание, общаюсь как человек — и не прошу выходных.\n\n"
        "Уже приношу заявки для:\n"
        "🛋 @SofaMasterBot\n🚘 @DetailingShowroomBot\n🎀 @SmartCloser15Bot\n🎓 @santafe2025_bot\n\n"
        "📌 Нажми кнопку ниже и расскажи о себе ✍️"
    )
    await msg.answer_photo(photo, caption=caption, reply_markup=main_keyboard)
@router.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    text = (
        "💰 <b>Услуги и цены:</b>\n\n"
        "— Умный Telegram-бот под ваш бизнес\n"
        "— Запись заявок, память, диалог как у человека\n"
        "— Ведение расписания, напоминания клиентам\n"
        "— Продающая структура и презентация\n\n"
        "🎁 <b>Первые 3 клиента — от 70 000₽</b> (вместо 150к+)\n"
        "🫂 Приводите клиента — получаете бонус до 30 000₽"
    )
    await callback.message.answer(text)
    await callback.answer()

@router.callback_query(F.data == "use_cases")
async def usecases_handler(callback: CallbackQuery):
    text = (
        "📍 <b>Где применяется:</b>\n"
        "— Продажа диванов и мебели\n"
        "— Автодетейлинг, шиномонтаж, ремонт\n"
        "— Курсы, наставничество, онлайн-школы\n"
        "— Запись на массаж, тату, ногти\n"
        "— Ведение заявок в B2B и консультации\n"
        "— И любые бизнесы с клиентами в Telegram"
    )
    await callback.message.answer(text)
    await callback.answer()

@router.callback_query(F.data == "start_form")
async def start_form_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("Как тебя зовут? (например: Артём)")
    await callback.answer()

@router.message(Form.name)
async def form_name_handler(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(Form.niche)
    await msg.answer("Чем занимаешься или из какой сферы?")

@router.message(Form.niche)
async def form_niche_handler(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    await state.set_state(Form.goal)
    await msg.answer("Что хочешь автоматизировать или получить от бота?")

@router.message(Form.goal)
async def form_goal_handler(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    await state.set_state(Form.traffic)
    await msg.answer("Как сейчас получаешь заявки? (инстаграм, реклама и т.п.)")

@router.message(Form.traffic)
async def form_traffic_handler(msg: Message, state: FSMContext):
    await state.update_data(traffic=msg.text)
    await state.set_state(Form.budget)
    await msg.answer("Примерный бюджет? (например: до 100к)")

@router.message(Form.budget)
async def form_budget_handler(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    await state.set_state(Form.contact)
    await msg.answer("Оставь контакт для связи: номер или @username")

@router.message(Form.contact)
async def form_contact_handler(msg: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    row = [
        datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        msg.from_user.full_name,
        msg.from_user.id,
        data.get("name", ""),
        data.get("niche", ""),
        data.get("goal", ""),
        data.get("traffic", ""),
        data.get("budget", ""),
        msg.text
    ]
    sheet_app.append_row(row)

    await msg.answer("✅ Заявка отправлена! Мы скоро свяжемся 🙌")
    await bot.send_message(OWNER_ID, f"📬 Новая заявка:\n\n"
                                     f"👤 {data.get('name')} | @{msg.from_user.username}\n"
                                     f"🧩 {data.get('niche')}\n"
                                     f"🎯 {data.get('goal')}\n"
                                     f"📢 {data.get('traffic')}\n"
                                     f"💸 {data.get('budget')}\n"
                                     f"📞 {msg.text}")

# 🧠 AI-ответы и память (опционально добавить позже)

# 🚀 Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
