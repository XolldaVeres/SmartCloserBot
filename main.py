import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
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

def load_memory():
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

def remember(user_id: int, key: str, value: str):
    memory = load_memory()
    uid = str(user_id)
    if uid not in memory:
        memory[uid] = {}
    memory[uid][key] = value
    save_memory(memory)

def recall(user_id: int):
    memory = load_memory()
    return memory.get(str(user_id), {})

class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\ud83d\udce5 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="\ud83d\udca1 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="\ud83d\udcca Почему это работает?", callback_data="why")],
        [InlineKeyboardButton(text="\ud83d\udcc8 Истории успеха", callback_data="success")],
        [InlineKeyboardButton(text="\ud83d\udcbc Услуги", callback_data="services")],
        [InlineKeyboardButton(text="\ud83d\udcde Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="\u2764\ufe0f Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="\u2753 Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    name = message.from_user.first_name or message.from_user.username
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"<b>\u2728 Привет, {name}!</b> Я — Элиан, Telegram-ассистентка 🧵\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. \ud83c\udfad\n\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!"
    )
    await message.answer_photo(photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("\u2764\ufe0f Как к вам обращаться?\n(Например: Анна, Илья, «Команда ABC»)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    remember(message.from_user.id, "name", message.text)
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("\ud83e\udde9 Что вы делаете?\n(Кратко: ниша, услуга, проект)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("\ud83c\udf1f Что ожидаете от бота?\n(Пример: заявки, консультации, аналитика)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    remember(message.from_user.id, "goal", message.text)
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("\ud83d\udd27 Какие функции важны?\n(Например: анкеты, кнопки, CRM-интеграция)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("\ud83d\udcde Как с вами связаться?\n(Telegram, номер, сайт, почта)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("\ud83d\udccc Хотите добавить пример или подробнее описать? (Фото, видео, голос, текст)")

@dp.message(Form.media, F.photo)
async def form_photo(message: Message, state: FSMContext):
    await state.update_data(media="[Фото]")
    file_id = message.photo[-1].file_id
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await bot.send_photo(OWNER_ID, file_id, caption=f"\ud83d\udccc Новая заявка:\n{result}")
    await message.answer("\u2705 Спасибо! Всё передано. С вами свяжутся в ближайшее время \ud83d\udc96")
    await state.clear()

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("\u2705 Спасибо! Всё передано. С вами свяжутся в ближайшее время \ud83d\udc96")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
    await state.clear()

@dp.message()
async def gpt_reply(message: Message, state: FSMContext):
    if await state.get_state():
        return
    memory = recall(message.from_user.id)
    prompt = (
        f"Ты — Элиан, Telegram‑ассистент. Пиши тепло, живо, по‑человечески. Обращайся по имени: {memory.get('name', message.from_user.first_name)}.\n"
        f"Он(а) любит: {memory.get('goal', 'ещё не делился предпочтениями')}"
    )
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message.text}
            ],
            max_tokens=300,
            temperature=0.8
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT error: {e}")
        await message.answer("\u26a0\ufe0f Что-то пошло не так. Попробуй ещё раз.")

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
