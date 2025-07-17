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
if not os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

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
        await message.answer("С возвращением! Чем могу быть полезна? 😊")
        return

    name = message.from_user.first_name
    memory[user_id] = {"name": name, "greeted": True, "interests": []}
    save_memory(memory)

    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — Элиан, Telegram-ассистентка 🤍\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎭\n\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!"
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.message(Form.media, F.photo)
async def collect_photos(message: Message, state: FSMContext):
    data = await state.get_data()
    media_list = data.get("media", [])
    media_list.append(message.photo[-1].file_id)
    await state.update_data(media=media_list)

@dp.message(Form.media, F.text)
async def finish_form(message: Message, state: FSMContext):
    await state.update_data(comment=message.text)
    data = await state.get_data()

    text = (
        "<b>Новая заявка:</b>\n"
        f"<b>Name:</b> {data.get('name')}\n"
        f"<b>Business:</b> {data.get('business')}\n"
        f"<b>Goal:</b> {data.get('goal')}\n"
        f"<b>Functions:</b> {data.get('functions')}\n"
        f"<b>Contacts:</b> {data.get('contacts')}\n"
        f"<b>Media:</b> {data.get('comment') if data.get('comment') else '—'}"
    )

    media = data.get("media", [])
    if media:
        album = [InputMediaPhoto(media=m) for m in media]
        await bot.send_media_group(OWNER_ID, album)
    await bot.send_message(OWNER_ID, text)
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await state.clear()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @CVmorion\n📞 Номер: 89990804597")
    await call.answer()

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
