import os
import logging
import asyncio
import json
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto, InputMediaVideo, InlineKeyboardMarkup, InlineKeyboardButton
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

def read_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def write_memory(data):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def update_user_memory(user_id, key, value):
    memory = read_memory()
    user_id = str(user_id)
    if user_id not in memory:
        memory[user_id] = {}
    memory[user_id][key] = value
    write_memory(memory)

def get_user_memory(user_id):
    return read_memory().get(str(user_id), {})

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📨 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="📲 Мои контакты", url="https://t.me/CVmorion")]
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    name = message.from_user.first_name or message.from_user.username or "друг"
    update_user_memory(message.from_user.id, "name", name)
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — Элиан, Telegram-ассистентка 🤍\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎭\n\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!"
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call: CallbackQuery, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться? (Например: Анна, Илья, Команда ABC)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    update_user_memory(message.from_user.id, "name", message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Что вы делаете? (Кратко: ниша, услуга, проект)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что ожидаете от бота? (Пример: заявки, консультации, аналитика)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции важны? (Например: анкеты, кнопки, CRM-интеграция)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Как с вами связаться? (Telegram, номер, сайт, почта)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Хотите добавить пример или подробнее описать? (Фото, видео, голос, текст)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message)
    data = await state.get_data()
    user_data = "\n".join(f"<b>{k.capitalize()}</b>: {v.text if hasattr(v, 'text') else v}" for k, v in data.items() if k != "media")
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")

    media = data["media"]
    files = []
    if media.photo:
        files = [InputMediaPhoto(media=photo.file_id) for photo in media.photo]
    elif media.video:
        files = [InputMediaVideo(media=media.video.file_id)]

    if files:
        await bot.send_media_group(OWNER_ID, media=files)
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{user_data}")
    await state.clear()

async def gpt_answer(message: Message):
    memory = get_user_memory(message.from_user.id)
    name = memory.get("name") or message.from_user.first_name or message.from_user.username or "друг"
    prompt = (
        f"Ты — Элиан, Telegram‑ассистентка. Пиши тепло, по-женски, с поддержкой. Не повторяй привет в каждом ответе.\n"
        f"Обращайся по имени: {name}.\n"
        f"Если что-то пользователь любит, помни это и упоминай иногда (например, пираты, барбекю).\n"
        f"Пиши не более 300 символов.\n"
    )
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message.text}
            ],
            max_tokens=300,
            temperature=0.85,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logging.error(f"Ошибка GPT: {e}")
        return "Прости, что-то пошло не так. Попробуй ещё раз 💔"

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    reply = await gpt_answer(message)
    await message.answer(reply)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
