import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from openai import AsyncOpenAI

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

MEMORY_FILE = "memory.json"
if not os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="📊 Почему это работает?", callback_data="why")],
        [InlineKeyboardButton(text="📈 Истории успеха", callback_data="success")],
        [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message, state: FSMContext):
    memory = load_memory()
    user_id = str(message.from_user.id)
    greeted = memory.get(user_id, {}).get("greeted")
    if greeted:
        return

    name = message.from_user.first_name
    memory[user_id] = {"name": name, "greeted": True, "interests": []}
    save_memory(memory)

    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"<b>✨ Привет, {name}!</b> Я — Элиан, Telegram-ассистентка 🤍\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎭\n\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!"
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться?")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Что вы делаете?")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что ожидаете от бота?")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции важны?")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Как с вами связаться?")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Хотите добавить пример или подробнее описать? (Фото, текст и т.д.)")

@dp.message(Form.media)
async def form_media(message: Message, state: FSMContext):
    data = await state.get_data()
    media = data.get("media", [])
    if message.photo:
        media.append(message.photo[-1].file_id)
        await state.update_data(media=media)
    else:
        await state.update_data(text=message.text)
        data = await state.get_data()
        memory = load_memory()
        user_id = str(message.from_user.id)
        memory[user_id]["name"] = data.get("name")
        save_memory(memory)

        msg = f"<b>Новая заявка:</b>\n"
        msg += f"<b>Имя:</b> {data.get('name')}\n"
        msg += f"<b>Бизнес:</b> {data.get('business')}\n"
        msg += f"<b>Цель:</b> {data.get('goal')}\n"
        msg += f"<b>Функции:</b> {data.get('functions')}\n"
        msg += f"<b>Контакты:</b> {data.get('contacts')}"

        if data.get("media"):
            group = [InputMediaPhoto(media=m) for m in data["media"]]
            await bot.send_media_group(OWNER_ID, group)
        await bot.send_message(OWNER_ID, msg)
        await message.answer("✅ Спасибо! Всё передано. С вами свяжутся 💖")
        await state.clear()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    try:
        folder = "images/reviews"
        photos = [f for f in os.listdir(folder) if f.endswith(".jpg")]
        media = [InputMediaPhoto(media=FSInputFile(f"{folder}/{f}")) for f in photos]
        await bot.send_media_group(call.message.chat.id, media)
    except:
        await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    await call.answer()

@dp.callback_query(F.data.in_(["features", "why", "success", "services", "contacts", "help"]))
async def info_buttons(call):
    text_map = {
        "features": "✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы",
        "why": "📊 Почему Telegram‑бот — это выгодно?\n• Автоматизирует 80% общения\n• Работает 24/7\n• Выглядит живым и вызывает доверие",
        "success": "🏆 Истории успеха:\n• Клиент с автоуслугами стал получать в 5 раз больше обращений",
        "services": "💼 Услуги:\n• Простой бот: 5–10 тыс. ₽\n• С CRM и ИИ: 20–50 тыс. ₽",
        "contacts": "📱 Telegram: @your_manager\n📞 Номер: 89990804597",
        "help": "💬 Если что-то неясно — я помогу! Просто напишите."
    }
    await call.message.answer(text_map.get(call.data, ""))
    await call.answer()

async def gpt_reply(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    user = memory.get(user_id, {})
    name = user.get("name", message.from_user.first_name)
    interests = user.get("interests", [])

    prompt = f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде. Имя клиента: {name}. Интересы: {', '.join(interests)}. Говори тепло, без повторов."

    try:
        r = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message.text}
            ],
            max_tokens=300,
            temperature=0.85
        )
        await message.answer(r.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT ошибка: {e}")
        await message.answer("Что-то пошло не так 😔 Попробуем позже.")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    await gpt_reply(message)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
