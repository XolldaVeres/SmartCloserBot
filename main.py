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
media_group_cache = {}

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
    result = "\n".join([
        f"<b>Имя</b>: {data.get('name')}",
        f"<b>Бизнес</b>: {data.get('business')}",
        f"<b>Цель</b>: {data.get('goal')}",
        f"<b>Функции</b>: {data.get('functions')}",
        f"<b>Контакты</b>: {data.get('contacts')}",
        f"<b>Дополнительно</b>: {data.get('media')}",
    ])
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    if message.media_group_id:
        media_group_cache[message.media_group_id] = {
            "text": result,
            "photos": [message.photo[-1].file_id]
        }
    else:
        await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
        if message.photo:
            await bot.send_photo(OWNER_ID, message.photo[-1].file_id, caption="📎 Фото из заявки")
    await state.clear()

@dp.message(F.photo & F.media_group_id)
async def handle_media_group(message: Message):
    group = media_group_cache.get(message.media_group_id)
    if group:
        group["photos"].append(message.photo[-1].file_id)

@dp.message(F.media_group_id)
async def send_album(message: Message):
    group = media_group_cache.pop(message.media_group_id, None)
    if group:
        media = [InputMediaPhoto(media=photo) for photo in group["photos"]]
        await bot.send_media_group(OWNER_ID, media)
        await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{group['text']}")

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer(
        "✨ Я могу:\n• Принимать заявки\n• Вести диалог\n• Интегрировать CRM и рассылки\n• Давать отчёты и вовлекать через квизы\n\nНапишите, если хотите обсудить 📩"
    )
    await call.answer()

@dp.callback_query(F.data == "why")
async def why(call):
    await call.message.answer(
        "📊 Почему Telegram‑бот — это выгодно?\n\n"
        "• Автоматизирует 80% общения\n• Работает 24/7\n• Выглядит живым и вызывает доверие\n• Продаёт без давления\n• Вовлекает лучше, чем «холодные» рассылки"
    )
    await call.answer()

@dp.callback_query(F.data == "success")
async def success(call):
    await call.message.answer(
        "🏆 Истории успеха:\n\n"
        "• Клиент с автоуслугами стал получать в 5 раз больше обращений\n"
        "• Консультанту бот экономит 20+ часов в неделю\n"
        "• Бизнес с нуля получил первых клиентов через ИИ‑бота"
    )
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call):
    await call.message.answer(
        "💼 Услуги и цены:\n\n"
        "• Простой бот с заявкой: 5 000 – 10 000 ₽\n"
        "• С квизами, CRM, рассылкой: 20 000 – 50 000 ₽\n"
        "• Под ключ: дизайн, ИИ, сопровождение — индивидуально 💎"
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

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

async def gpt_answer(message: Message, state: FSMContext):
    user_id = str(message.from_user.id)
    memory = load_memory()
    user_data = memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)

    text_lower = message.text.lower()
    if text_lower in ["что я люблю", "что я люблю?"]:
        interests = user_data.get("interests", [])
        if interests:
            await message.answer(f"Ты рассказывал(а), что любишь: {', '.join(interests)} 🧡")
        else:
            await message.answer("Ты пока не делился интересами. Расскажешь, что тебе нравится? 😊")
        return

    keywords = ["газет", "книг", "пират", "барбекю", "машин"]
    interests = user_data.get("interests", [])
    added = False
    for keyword in keywords:
        if keyword in text_lower and keyword not in interests:
            interests.append(keyword)
            added = True
    if added:
        user_data["interests"] = interests
        memory[user_id] = user_data
        save_memory(memory)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде: рада, готова, помогу. "
        f"Говори живо, по-доброму, уважительно. "
        f"Имя собеседника: {name}. "
        f"Её интересы: {', '.join(interests)}. "
        f"Будь краткой. Без повторов, без слов 'запомнила'. Ответ до 300 символов."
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
        await message.answer("Ой… что-то пошло не так 😔 Попробуйте позже.")

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    await gpt_answer(message, state)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
