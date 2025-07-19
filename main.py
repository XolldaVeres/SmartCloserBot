import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup,
    InputMediaPhoto, CallbackQuery
)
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
    budget = State()
    contacts = State()
    media = State()

keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
    [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
    [InlineKeyboardButton(text="📊 Почему это работает?", callback_data="why")],
    [InlineKeyboardButton(text="📈 Истории успеха", callback_data="success")],
    [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
    [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
     InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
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
    if (await state.get_data()).get("greeted"):
        return
    await state.update_data(greeted=True, client_name=message.from_user.first_name)
    photo = FSInputFile("images/photo1.jpg")
    text = (
        f"<b>✨ Привет, {message.from_user.first_name}!</b>\n"
        f"Я — Элиан, Telegram-ассистентка 🤍\n\n"
        "Я — часть вашей команды: слушаю, подсказываю, собираю заявки, говорю по делу — с теплом и вниманием.\n"
        "Готова помочь, обсудить идеи и быть полезной на 200% 💡\n\n"
        "💎 Это демо-бот для детейлинг студии.\n"
        "Вы можете заказать такого же под ваш бизнес или сделать лучше. Стоимость зависит от задач.\n"
        "Ссылка на демо: @DetailingShowroomBot"
    )
    await message.answer_photo(photo, caption=text, reply_markup=keyboard)

@dp.callback_query(F.data == "start_form")
async def start_form(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📝 Чтобы заказать такого же Telegram-бота (или с доп. функциями), просто заполни форму:")
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться?\n(Анна, Илья, Команда...)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Чем занимаетесь?\n(Ниша, услуга, проект)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что должен делать бот?\n(Напр: заявки, ответы, консультации)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции важны?\n(Кнопки, анкеты, ИИ, CRM...)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.budget)
    await message.answer("💰 Бюджет?\n(до 10 000₽, от 50 000₽...)")

@dp.message(Form.budget)
async def form_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Как связаться?\n(Telegram, номер, сайт)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Есть пример или пожелания?\n(Фото, видео, голос, ссылка, описание)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text or "—")
    data = await state.get_data()
    rus_labels = {
        "name": "Имя", "business": "Бизнес", "goal": "Цель",
        "functions": "Функции", "budget": "Бюджет",
        "contacts": "Контакты", "media": "Медиа"
    }
    result = "\n".join(f"<b>{rus_labels.get(k, k)}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
    if message.photo:
        await bot.send_photo(OWNER_ID, message.photo[-1].file_id, caption="📎 Фото из заявки")
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call: CallbackQuery):
    await call.message.answer("✨ Я умею:\n• Принимать заявки\n• Вести диалоги\n• Интеграция с CRM\n• Вовлекать и продавать")
    await call.answer()

@dp.callback_query(F.data == "why")
async def why(call: CallbackQuery):
    await call.message.answer("📊 Telegram-бот помогает:\n• Автоматизировать общение\n• Работать 24/7\n• Выглядеть живым\n• Продавать без давления")
    await call.answer()

@dp.callback_query(F.data == "success")
async def success(call: CallbackQuery):
    await call.message.answer("🏆 Примеры успеха:\n• Автоуслуги: +5x заявок\n• Консультант: -20ч/нед на переписку\n• Стартап: первые клиенты через бота")
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call: CallbackQuery):
    await call.message.answer("💼 Услуги:\n• Простой бот — 5–10 тыс ₽\n• С ИИ и CRM — от 20 тыс ₽\n• Под ключ — по договорённости")
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call: CallbackQuery):
    await call.message.answer("📱 Telegram: @your_manager\n📞 Номер: 89990804597")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call: CallbackQuery):
    try:
        folder = "images/reviews"
        media_group = []
        for filename in os.listdir(folder):
            if filename.endswith(".jpg"):
                path = os.path.join(folder, filename)
                media_group.append(InputMediaPhoto(media=FSInputFile(path)))
        if media_group:
            await bot.send_media_group(call.message.chat.id, media=media_group)
        else:
            await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    except Exception as e:
        logging.error(f"Ошибка при отправке отзывов: {e}")
        await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call: CallbackQuery):
    await call.message.answer("❓ Напиши, если что-то непонятно — я помогу!")
    await call.answer()

async def gpt_answer(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    user_data = memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)

    interests = user_data.get("interests", [])
    for word in ["море", "космос", "кофе", "музыка", "бот"]:
        if word in message.text.lower() and word not in interests:
            interests.append(word)
    user_data["interests"] = interests
    memory[user_id] = user_data
    save_memory(memory)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде, уверенно, но мягко.\n"
        f"Имя клиента: {name}. Интересы: {', '.join(interests)}.\n"
        f"Отвечай понятно и по делу, не повторяй приветствий."
    )

    try:
        r = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": message.text}],
            max_tokens=300,
            temperature=0.88
        )
        await message.answer(r.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT ошибка: {e}")
        await message.answer("⚠️ Что-то пошло не так. Попробуем позже.")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if not await state.get_state():
        await gpt_answer(message, state)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(dp.start_polling(bot))
