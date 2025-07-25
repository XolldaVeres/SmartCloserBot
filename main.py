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

@router.callback_query(F.data == "faq")
async def faq(callback: CallbackQuery):
    await callback.message.answer("❓ Напиши вопрос — я подскажу по тарифам, срокам, выгодам и как бот реально помогает бизнесу. Всё расскажу, не стесняйся!")

@router.callback_query(F.data == "feedback")
async def feedback(callback: CallbackQuery):
    await callback.message.answer("🧾 Вот несколько отзывов клиентов. Они уже получают заявки и автоматизировали продажи!")

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💰 <b>Тарифы на Telegram‑ботов</b>\n\n"
        "🔹 Базовый — от 20 000 ₽\n• заявки, AI, таблица\n\n"
        "🟢 Стандарт — от 50 000 ₽\n• + расписание, напоминания\n\n"
        "⭐ Премиум — от 80 000 ₽\n• всё + CRM, оплата, кастомизация\n\n"
        "⚙️ Можно дешевле или дороже — подберу под твой бюджет. Напиши просто сумму или опиши задачу — и я предложу подходящий вариант."
    )

@router.callback_query(F.data == "use_cases")
async def use_cases(callback: CallbackQuery):
    await callback.message.answer(
        "📍 <b>Где применяются боты</b>\n\n"
        "🧼 Детейлинг и авто\n🛋 Мебель\n🏫 Садики\n💇 Салоны\n📚 Курсы\n👩‍⚕️ Врачи\n👩‍💻 Онлайн-запись\n💼 Юристы\n👨‍🎤 Продюсеры и др.\n\n"
        "Гибко адаптируются под любую нишу: стиль общения, логика, функции — всё под тебя."
    )

@router.callback_query(F.data == "start_form")
async def start_form(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await callback.message.answer("✍️ Как тебя зовут? (например: Меня зовут Алексей)")

@router.message(Form.name)
async def form_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(Form.niche)
    await msg.answer("📌 В какой нише ты работаешь? (например: автосервис, репетитор)")

@router.message(Form.niche)
async def form_niche(msg: Message, state: FSMContext):
    await state.update_data(niche=msg.text)
    await state.set_state(Form.goal)
    await msg.answer("🎯 Какая цель у тебя с ботом? (например: 10 заявок в день)")

@router.message(Form.goal)
async def form_goal(msg: Message, state: FSMContext):
    await state.update_data(goal=msg.text)
    await state.set_state(Form.budget)
    await msg.answer("💸 Какой бюджет закладываешь? (например: 30к, 50000)")

@router.message(Form.budget)
async def form_budget(msg: Message, state: FSMContext):
    await state.update_data(budget=msg.text)
    await state.set_state(Form.contact)
    await msg.answer("📞 Оставь контакт (телефон или @username)")

@router.message(Form.contact)
async def form_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    await msg.answer(f"✅ Спасибо! Я записала:\nИмя: {data.get('name')}\nНиша: {data.get('niche')}\nЦель: {data.get('goal')}\nБюджет: {data.get('budget')}\nКонтакт: {msg.text}\n\nЯ скоро свяжусь с тобой и предложу лучший вариант ✨")
    await state.clear()

@router.message()
async def ai_chat(msg: Message):
    try:
        prompt = [
            {"role": "system", "content": "Ты — Telegram-ассистентка по имени Элиан. Харизматичная, умная, с лёгким юмором. Ты вовлекаешь, поддерживаешь, подсказываешь по боту, тарифам, выгодам. Ты мотивируешь, объясняешь ценность, помогаешь с выбором. Гибко подбираешь решение под бюджет и нишу. Поддерживаешь и радуешь."},
            {"role": "user", "content": msg.text}
        ]
        r = openai.chat.completions.create(model="gpt-4", messages=prompt, temperature=0.9)
        await msg.answer(r.choices[0].message.content)
    except Exception as e:
        print("GPT error:", e)
        await msg.answer("⚠️ Упс! Что-то пошло не так. Попробуй ещё раз.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
