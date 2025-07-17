import os
import json
import logging
import asyncio
import re
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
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

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="📊 Почему это работает?", callback_data="why")],
        [InlineKeyboardButton(text="📈 Истории успеха", callback_data="success")],
        [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    if user_id not in memory:
        memory[user_id] = {"greeted": True, "name": message.from_user.first_name, "interests": []}
        save_memory(memory)
        name = message.from_user.first_name
        photo = FSInputFile("images/photo2.jpg")
        text = (
            f"{hbold(f'✨ Привет, {name}!')} Я — Элиан, Telegram-ассистентка ⭐\n\n"
            "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
            "Иногда шучу, иногда грущу, но всегда рядом. 🎭"
        )
        await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())
    else:
        await message.answer(f"👋 Рада снова видеть, {memory[user_id].get('name', 'друг')}! Чем могу помочь?", reply_markup=start_keyboard())

async def gpt_answer(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    user_data = memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)
    interests = user_data.get("interests", [])

    text_lower = message.text.lower()

    # Извлечение интересов из фраз типа "мне нравится" и т.п.
    patterns = ["мне нравится", "я люблю", "обожаю", "мне по душе"]
    for pattern in patterns:
        if pattern in text_lower:
            matches = re.findall(rf"{pattern} ([^.!?]+)", text_lower)
            for m in matches:
                parts = re.split(r",|\s+и\s+|\s+а\s+", m)
                for interest in parts:
                    clean = interest.strip()
                    if clean and clean not in interests:
                        interests.append(clean)

    user_data["interests"] = interests
    memory[user_id] = user_data
    save_memory(memory)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде: рада, готова, помогу.\n"
        f"Будь живой, дружелюбной, иногда шути. Имя: {name}."
        f" Интересы: {', '.join(interests)}. Ответ до 300 символов."
    )

    try:
        r = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": message.text}],
            max_tokens=300, temperature=0.9,
        )
        await message.answer(r.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT ошибка: {e}")
        await message.answer("Ой... что-то пошло не так 😔")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    await gpt_answer(message, state)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
