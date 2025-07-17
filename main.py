import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, InputFile
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.markdown import hbold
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

class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

FIELD_NAMES = {
    "name": "Имя",
    "business": "Чем занимается",
    "goal": "Цель",
    "functions": "Функции",
    "contacts": "Контакты",
    "media": "Медиа"
}

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def remember_user(user_id: int, name: str):
    memory = load_memory()
    if str(user_id) not in memory:
        memory[str(user_id)] = {"name": name}
        save_memory(memory)

def get_user_name(user):
    memory = load_memory()
    return memory.get(str(user.id), {}).get("name") or user.first_name or user.username or "друг"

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
async def cmd_start(message: Message):
    name = message.from_user.first_name
    remember_user(message.from_user.id, name)
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — Элиан, Telegram-ассистент с характером 🤍\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎭\n\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!"
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться?\n(Например: Анна, Илья, «Команда ABC»)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    remember_user(message.from_user.id, message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Что вы делаете?\n(Кратко: ниша, услуга, проект)")

@dp.message(Form.business, Form.goal, Form.functions, Form.contacts)
async def form_text_fields(message: Message, state: FSMContext):
    current = await state.get_state()
    key = current.split(":")[-1]
    await state.update_data({key: message.text})
    next_state = {
        "business": Form.goal,
        "goal": Form.functions,
        "functions": Form.contacts,
        "contacts": Form.media
    }.get(key)
    if next_state:
        await state.set_state(next_state)
        await message.answer({
            Form.goal: "🎯 Что ожидаете от бота?",
            Form.functions: "🔧 Какие функции важны?",
            Form.contacts: "📞 Как с вами связаться?",
            Form.media: "📎 Хотите добавить пример или подробнее описать?"
        }[next_state])

@dp.message(Form.media)
async def form_media(message: Message, state: FSMContext):
    data = await state.get_data()
    media_info = ""
    if message.photo:
        media_info = "Фото: получено"
    elif message.video:
        media_info = "Видео: получено"
    else:
        media_info = message.text or "(нет данных)"
    await state.update_data(media=media_info)

    data = await state.get_data()
    result = "\n".join(f"<b>{FIELD_NAMES.get(k,k)}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
    await state.clear()

@dp.callback_query(F.data.in_(["features", "why", "success", "services", "contacts", "feedback", "help"]))
async def static_sections(call):
    content = {
        "features": "✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы",
        "why": "📊 Почему Telegram‑бот — это выгодно?\n\n• Автоматизирует 80% общения\n• Обрабатывает заявки 24/7\n• Продаёт без давления",
        "success": "🏆 Истории успеха:\n\n• Клиент с автоуслугами — +5x заявок\n• Консультант — минус 20 часов рутины\n• Новичок — первые клиенты через бота",
        "services": "💼 Услуги:\n\n• Базовый бот: 5–10 тыс.\n• С ИИ и CRM: 20–50 тыс.\n• Полный под ключ — по запросу",
        "contacts": "📱 Telegram: @your_manager\n📞 Номер: 89990804597",
        "feedback": "❤️ Отзывы скоро будут!",
        "help": "💬 Напишите мне любое сообщение — я отвечу!"
    }
    await call.message.answer(content[call.data])
    await call.answer()

async def gpt_answer(message: Message):
    user = message.from_user
    name = get_user_name(user)
    user_input = message.text.strip()

    greetings = ["привет", "здравствуй", "хай", "добрый день"]
    if user_input.lower() in greetings:
        user_input = ""

    sys_prompt = (
        f"Ты — Элиан, Telegram‑ассистент. Отвечай как женщина: мягко, с заботой.\n"
        f"Говори как человек: без шаблонов, естественно.\n"
        f"Учитывай эмоции и настроение. Можно с юмором или поддержкой.\n"
        f"Не повторяй приветствие, если пользователь уже начал разговор.\n"
        f"Максимум 300 символов.\n"
        f"Обращайся по имени: {name}."
    )
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_input}
            ],
            max_tokens=300,
            temperature=0.85,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logging.error(f"Ошибка GPT: {e}")
        return "Прости, возникла ошибка в моём сердце 😔 Попробуй ещё раз."

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    remember_user(message.from_user.id, message.from_user.first_name)
    reply = await gpt_answer(message)
    await message.answer(reply)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
