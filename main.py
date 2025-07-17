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
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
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
    memory = load_memory()
    user_id = str(message.from_user.id)
    if memory.get(user_id, {}).get("greeted"):
        await message.answer(f"👋 Рада снова видеть, {memory[user_id].get('name', 'друг')}! Чем могу помочь?", reply_markup=start_keyboard())
        return
    memory[user_id] = {
        "greeted": True,
        "name": message.from_user.first_name,
        "interests": []
    }
    save_memory(memory)
    await state.update_data(greeted=True, client_name=message.from_user.first_name)
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {message.from_user.first_name}!')} Я — Элиан, Telegram-ассистентка ⭐\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎭"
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
    await state.update_data(media=message.text if message.text else "—")
    data = await state.get_data()

    result = (
        f"<b>Новая заявка:</b>\n"
        f"<b>Имя</b>: {data.get('name')}\n"
        f"<b>Бизнес</b>: {data.get('business')}\n"
        f"<b>Цель</b>: {data.get('goal')}\n"
        f"<b>Функции</b>: {data.get('functions')}\n"
        f"<b>Контакты</b>: {data.get('contacts')}\n"
        f"<b>Дополнительно</b>: {data.get('media')}"
    )

    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, result)

    if message.photo:
        await bot.send_photo(OWNER_ID, photo=message.photo[-1].file_id, caption="📎 Фото из заявки")
    elif message.media_group_id:
        photos = [InputMediaPhoto(media=p.file_id) for p in message.photo]
        await bot.send_media_group(OWNER_ID, photos)
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer("✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы")
    await call.answer()

@dp.callback_query(F.data == "why")
async def why(call):
    await call.message.answer("📊 Telegram‑бот — это:\n• Автоматизация 80% общения\n• 24/7 работа\n• Живой стиль и доверие\n• Больше продаж без давления")
    await call.answer()

@dp.callback_query(F.data == "success")
async def success(call):
    await call.message.answer("🏆 Истории:\n• Автоуслуги: +500% обращений\n• Консультант: экономия 20+ часов в неделю\n• Бот помог запустить первый бизнес")
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call):
    await call.message.answer("💼 Услуги:\n• Бот с заявкой: 5–10 тыс ₽\n• С CRM/ИИ: 15–30 тыс ₽\n• Под ключ — индивидуально")
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📞 Номер: 89990804597\n📨 Telegram: @your_manager")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    try:
        folder = "images/reviews"
        files = [InputMediaPhoto(FSInputFile(f"{folder}/{f}")) for f in os.listdir(folder) if f.endswith(".jpg")]
        if files:
            await bot.send_media_group(call.message.chat.id, media=files)
        else:
            await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    except:
        await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

async def gpt_answer(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    user_data = memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)
    interests = user_data.get("interests", [])

    text_lower = message.text.lower()
    patterns = ["мне нравится", "я люблю", "обожаю", "меня радует", "интересуюсь"]
    for pattern in patterns:
        if pattern in text_lower:
            matches = re.findall(rf"{pattern} ([^.!?]+)", text_lower)
            for m in matches:
                for part in re.split(r",|\s+и\s+|\s+а\s+", m):
                    i = part.strip()
                    if i and i not in interests:
                        interests.append(i)

    user_data["interests"] = interests
    memory[user_id] = user_data
    save_memory(memory)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде. "
        f"Имя пользователя: {name}. Его интересы: {', '.join(interests)}. "
        f"Пиши дружелюбно, с уважением. Ответ до 300 символов, можно шутку."
    )

    try:
        r = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": message.text}],
            max_tokens=300, temperature=0.85,
        )
        await message.answer(r.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT ошибка: {e}")
        await message.answer("Ой… что-то пошло не так 😔")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    await gpt_answer(message, state)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
