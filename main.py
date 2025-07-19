import os
import json
import logging
import asyncio
import re
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from openai import AsyncOpenAI

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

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

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

def is_gibberish(text):
    return (
        len(text) <= 2 or
        bool(re.fullmatch(r"[^\w\s]+", text)) or
        bool(re.fullmatch(r"(.)\1{4,}", text)) or
        bool(re.fullmatch(r"[a-zA-Zа-яА-Я]{1,2}", text)) or
        bool(re.fullmatch(r"(?:[a-zA-Zа-яА-Я0-9]{2,}\s*){1,2}", text)) and len(set(text.lower())) < 5
    )

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Функции и примеры", callback_data="features")],
        [InlineKeyboardButton(text="📦 Примеры и цены", callback_data="usecases")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Частые вопросы", callback_data="faq")]
    ])

faq_answers = {
    "1": "❓ Зачем мне вообще бот?\n🤖 Чтобы продавать, объяснять и сопровождать клиента 24/7, не тратя ваш ресурс.",
    "2": "❓ У меня сайт, зачем ещё бот?\n🌐 Сайт ждёт. Бот сам пишет, отвечает, вовлекает, напоминает.",
    "3": "❓ Он заменит менеджера?\n👌 Частично. Он снимает 80% рутинных задач: заявки, фильтрация, объяснение.",
    "4": "❓ Что он умеет?\n🧠 Принимать заявки, вести диалог, давать советы, быть вежливым и деловым.",
    "5": "❓ А если никто не пишет?\n📢 Бот можно соединить с рассылкой, рекламой, поиском клиентов. Он всегда готов.",
    "6": "❓ Сложно ли пользоваться?\n📱 Нет. Нажал кнопку — и всё работает. Никаких приложений, всё в Telegram.",
    "7": "❓ Чем бот лучше лендинга?\n⚡ Бот общается, объясняет, вовлекает. Лендинг — просто витрина.",
    "8": "❓ Сколько стоит содержание?\n💰 Только хостинг и OpenAI: от 300 до 1500₽ в месяц."
}

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    if memory.get(user_id, {}).get("greeted"):
        return

    name = message.from_user.first_name
    memory[user_id] = memory.get(user_id, {})
    memory[user_id]["greeted"] = True
    memory[user_id]["name"] = name
    save_memory(memory)

    photo = FSInputFile("images/photo2.jpg")
    caption = (
        f"<b>✨ Привет, {name}!</b>\n"
        "Я Элиан — Telegram-ассистентка 💁‍♀️\n\n"
        "Я не просто бот — я как часть вашей команды.\n"
        "Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
        "Готова обсудить идеи, настроить под ваш стиль и быть полезной на 200%!\n\n"
        "Иногда шучу, иногда грущу, но всегда рядом. 🎝"
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=caption, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call: CallbackQuery, state: FSMContext):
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
async def form_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text if message.text else "—")
    data = await state.get_data()
    text = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{text}")
    if message.photo:
        media = [InputMediaPhoto(media=p.file_id) for p in message.photo]
        if len(media) > 1:
            await bot.send_media_group(OWNER_ID, media=media)
        else:
            await bot.send_photo(OWNER_ID, photo=message.photo[-1].file_id)
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call: CallbackQuery):
    await call.message.answer("✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы\n\nНапишите, если хотите обсудить 📩")
    await call.answer()

@dp.callback_query(F.data == "usecases")
async def usecases(call: CallbackQuery):
    await call.message.answer("📦 Примеры и цены:\n• Автоуслуги: +5x заявок\n• Консультант: экономит 20 ч/нед\n• Студия: заменил администратора\n\n💰 Цены:\n• Простой: 5–10 тыс\n• С ИИ: 20–50 тыс\n• Под ключ: от 50 тыс")
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call: CallbackQuery):
    await call.message.answer("📱 Telegram: @CVmorion\n📞 Номер: 89990804597")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call: CallbackQuery):
    try:
        folder = "images/reviews"
        files = [f for f in os.listdir(folder) if f.endswith(".jpg")]
        if files:
            media = [InputMediaPhoto(media=FSInputFile(f"{folder}/{f}")) for f in files]
            await bot.send_media_group(call.message.chat.id, media=media)
        else:
            await call.message.answer("Пока нет отзывов 💬")
    except:
        await call.message.answer("Пока нет отзывов 💬")
    await call.answer()

@dp.message()
async def fallback(message: Message):
    if is_gibberish(message.text or ""):
        return
    memory = load_memory()
    name = memory.get(str(message.from_user.id), {}).get("name", "друг")
    prompt = f"Ты — Элиан, Telegram-ассистентка. Твой стиль: заботливый, живой, умный. Твоя задача — отвечать, вести беседу, подталкивать к заявке.\nКлиент {name} написал: {message.text}\nТвой ответ:"
    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        answer = response.choices[0].message.content.strip()
        await message.answer(answer)
    except Exception:
        await message.answer("⚡ Немного притормозила... Попробуйте ещё раз")

if __name__ == "__main__":
    import asyncio
    from aiogram import executor
    asyncio.run(dp.start_polling(bot))
