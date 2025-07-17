import os
import logging
import asyncio
import json
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, InputMediaVideo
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
    if not os.path.exists(MEMORY_FILE):
        return {}
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

memory = load_memory()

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
async def cmd_start(message: Message):
    user_id = str(message.from_user.id)
    name = message.from_user.first_name or message.from_user.username
    remembered = memory.get(user_id)
    if not remembered:
        memory[user_id] = {"name": name, "preferences": []}
        save_memory(memory)
    photo = FSInputFile("images/photo2.jpg")
    intro = (f"✨ Привет, {name}! Я — Элиан, Telegram‑ассистентка 🤍\n\n"
             "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу теплом и вниманием.\n"
             "Иногда шучу, иногда грущу, но всегда рядом. 🎭\n\n"
             "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!")
    if not remembered:
        await bot.send_photo(message.chat.id, photo=photo, caption=intro, reply_markup=start_keyboard())
    else:
        await message.answer("С возвращением, я снова рядом 🌟", reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться?\n(Например: Анна, Илья, «Команда ABC»)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Что вы делаете?\n(Кратко: ниша, услуга, проект)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что ожидаете от бота?\n(Пример: заявки, консультации, аналитика)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции важны?\n(Например: анкеты, кнопки, CRM-интеграция)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Как с вами связаться?\n(Telegram, номер, сайт, почта)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Хотите добавить пример или подробнее описать? (Фото, видео, голос, текст)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    user_id = message.from_user.id
    data = await state.get_data()
    media_group = []
    if message.photo:
        for p in message.photo:
            media_group.append(InputMediaPhoto(media=p.file_id))
    elif message.video:
        media_group.append(InputMediaVideo(media=message.video.file_id))
    result_text = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    if media_group:
        await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result_text}")
        await bot.send_media_group(OWNER_ID, media=media_group)
    else:
        await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result_text}")
    await state.clear()

async def gpt_answer(message: Message):
    user_id = str(message.from_user.id)
    user = memory.get(user_id, {})
    name = user.get("name") or message.from_user.first_name or message.from_user.username
    prompt = (
        f"Ты — Элиан, Telegram‑ассистентка. Говори мягко, с заботой, можно с юмором.\n"
        f"Обращайся по имени: {name}. Отвечай тепло, но по делу. Не используй мужскую форму.\n"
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
        return "Прости, я что-то запуталась 💫 Попробуй снова, пожалуйста."

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    reply = await gpt_answer(message)
    await message.answer(reply)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
