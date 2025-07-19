import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, CallbackQuery, FSInputFile,
    InlineKeyboardButton, InlineKeyboardMarkup,
    InputMediaPhoto
)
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
        [InlineKeyboardButton(text="💡 Функции и примеры", callback_data="features")],
        [InlineKeyboardButton(text="📦 Примеры и цены", callback_data="usecases")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Частые вопросы", callback_data="faq")]
    ])

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

faq_answers = {
    "1": "❓ Зачем мне вообще бот?\n🤖 Чтобы продавать, объяснять и сопровождать клиента 24/7, не тратя ваш ресурс.",
    "2": "❓ У меня сайт, зачем ещё бот?\n🌐 Сайт ждёт. Бот сам пишет, отвечает, вовлекает, напоминает.",
    "3": "❓ Он заменит менеджера?\n🙌 Частично. Он снимает 80% рутинных задач: заявки, фильтрация, объяснение.",
    "4": "❓ Что он умеет?\n🧠 Принимать заявки, вести диалог, давать советы, быть вежливым и деловым.",
    "5": "❓ А если никто не пишет?\n📢 Бот можно соединить с рассылкой, рекламой, поиском клиентов. Он всегда готов.",
    "6": "❓ Сложно ли пользоваться?\n📱 Нет. Нажал кнопку — и всё работает. Никаких приложений, всё в Telegram.",
    "7": "❓ Чем бот лучше лендинга?\n⚡ Бот общается, объясняет, вовлекает. Лендинг — просто витрина.",
    "8": "❓ Сколько стоит содержание?\n💰 Только хостинг и OpenAI: от 300 до 1500₽ в месяц."
}

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message, state: FSMContext):
    data = await state.get_data()
    if data.get("greeted"):
        return
    name = message.from_user.first_name
    await state.update_data(greeted=True, client_name=name)
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — Элиан, Telegram-ассистентка 🤍\n\n"
        "Я не просто бот — я как часть вашей команды. Умею слушать, подсказывать, собирать заявки и говорить по делу — с теплом и вниманием.\n"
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
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
    if message.photo:
        await bot.send_photo(OWNER_ID, message.photo[-1].file_id, caption="📎 Фото из заявки")
    elif message.media_group_id:
        media = [InputMediaPhoto(media=message.photo[-1].file_id)]
        await bot.send_media_group(OWNER_ID, media)
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer("✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы\n\nНапишите, если хотите обсудить 📩")
    await call.answer()

@dp.callback_query(F.data == "usecases")
async def usecases(call):
    await call.message.answer(
        "📦 Примеры и цены:\n\n"
        "• Автоуслуги: +5x заявок через бота\n"
        "• Консультант: экономит 20 часов/неделю\n"
        "• Студия: заменил администратора\n\n"
        "💰 Цены:\n• Базовый: 5–10 тыс.\n• ИИ+CRM: 20–50 тыс.\n• Под ключ: индивидуально 💎"
    )
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @your_manager\n📞 Номер: 89990804597")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    try:
        folder = "images/reviews"
        photos = [InputMediaPhoto(media=FSInputFile(f"{folder}/{f}"))
                  for f in os.listdir(folder) if f.endswith(".jpg")]
        if photos:
            await bot.send_media_group(call.message.chat.id, media=photos)
        else:
            await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    except:
        await call.message.answer("Пока нет отзывов, но скоро добавим 💬")
    await call.answer()

@dp.callback_query(F.data == "faq")
async def faq_menu(call: CallbackQuery):
    text = "🧠 Часто задаваемые вопросы. Выберите номер или задайте свой:\n"
    for num, ans in faq_answers.items():
        q_line = ans.split("?")[0] + "?"
        text += f"{num}. {q_line.strip()}\n"
    await call.message.answer(text)
    await call.answer()

async def gpt_answer(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    user_data = memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)

    text_lower = message.text.lower()

    interests = user_data.get("interests", [])
    for keyword in ["море", "космос", "кофе", "музыка", "юмор", "бот"]:
        if keyword in text_lower and keyword not in interests:
            interests.append(keyword)
            user_data["interests"] = interests
            memory[user_id] = user_data
            save_memory(memory)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде: рада, готова, помогу. "
        f"Говори с теплом, умом и лёгким юмором. "
        f"Имя собеседника: {name}. "
        f"Вот интересы: {', '.join(interests)}. "
        f"Будь живой, не повторяйся, не говори снова 'привет'."
    )

    try:
        r = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message.text}
            ],
            max_tokens=300,
            temperature=0.88
        )
        await message.answer(r.choices[0].message.content.strip())
    except Exception as e:
        logging.error(f"GPT ошибка: {e}")
        await message.answer("Что-то пошло не так 😔 Попробуем ещё раз чуть позже.")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return

    text_lower = message.text.lower()

    if text_lower in faq_answers:
        await message.answer(faq_answers[text_lower])
        return

    if any(x in text_lower for x in ["цена", "сколько стоит", "дорого", "стоимость"]):
        await message.answer("💰 Цены:\n• Простой бот: 5–10 тыс.\n• С ИИ и CRM: 20–50 тыс.\n• Под ключ — индивидуально 💎")
        return

    if any(x in text_lower for x in ["как заказать", "хочу", "где купить", "связаться"]):
        await message.answer("📩 Напишите прямо сюда или оставьте заявку через кнопку ниже!\nКонтакт: @your_manager")
        return

    if any(x in text_lower for x in ["что ты умеешь", "что можешь", "какие функции"]):
        await message.answer("🤖 Я умею:\n• Принимать заявки\n• Давать советы\n• Интегрироваться в CRM\n• Быть частью вашей команды.")
        return

    if any(x in text_lower for x in ["зачем", "а смысл", "нафига", "а нужен ли"]):
        await message.answer("💡 Я здесь, чтобы экономить ваше время, продавать, объяснять и вести клиента до результата.")
        return

    await gpt_answer(message, state)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
