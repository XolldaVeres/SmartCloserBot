import os
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message,
    FSInputFile,
    InputMediaPhoto,
    InlineKeyboardMarkup,
    InlineKeyboardButton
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
        [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    name = message.from_user.first_name
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — <b>Элиан</b>, ваш Telegram‑ассистент 💌\n\n"
        "Я помогу собирать заявки, отвечать на вопросы, подсказывать и вовлекать клиентов.\n"
        "Просто напишите — и я подскажу с теплом 😊"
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
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer(
        "✨ Я могу:\n"
        "• Принимать заявки\n"
        "• Вести диалог\n"
        "• Интегрировать CRM и рассылки\n"
        "• Давать отчёты и вовлекать через квизы\n\n"
        "Напишите, если хотите обсудить конкретно 📩"
    )
    await call.answer()

@dp.callback_query(F.data == "why")
async def why(call):
    await call.message.answer(
        "📊 Почему Telegram‑бот — это выгодно?\n\n"
        "• Автоматизирует 80% общения\n"
        "• Обрабатывает заявки 24/7\n"
        "• Выглядит живым, вызывает доверие\n"
        "• Продаёт без давления\n"
        "• Вовлекает вместо «холодных» рассылок\n\n"
        "Бот — это часть бренда. Он говорит тоном вашей команды, помогает, запоминается."
    )
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call):
    await call.message.answer(
        "💼 Услуги и цены:\n\n"
        "• Простой бот с заявкой: 5 000 – 10 000 ₽\n"
        "• Бот с рассылкой, квизами, CRM: 20 000 – 50 000 ₽\n"
        "• Полный под ключ — с дизайном, ИИ и сопровождением: от 60 000 ₽\n\n"
        "Напишите — подберём лучшее под ваш запрос!"
    )
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @your_manager\n🌐 Сайт: your-landing.site")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    folder = "images/reviews"
    files = sorted([f for f in os.listdir(folder) if f.endswith(".jpg")])
    media = [InputMediaPhoto(media=FSInputFile(f"{folder}/{f}")) for f in files]

    if media:
        await bot.send_media_group(call.message.chat.id, media)
    else:
        await call.message.answer("Пока нет отзывов 🙏")

    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

async def gpt_answer(user: Message):
    name = user.from_user.first_name
    sys = (
        "Ты — Элиан, дружелюбный Telegram‑ассистент. "
        "Отвечай тепло, по делу, как человек. "
        "Ограничься до 3 абзацев и максимум 200 слов. "
        f"Обращайся по имени: {name}."
    )
    try:
        resp = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": sys},
                {"role": "user", "content": user.text}
            ],
            max_tokens=200,
            temperature=0.8,
            n=1
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        logging.error(f"GPT Error: {e}")
        return "⚠️ Сейчас не могу ответить, попробуйте позже."

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    text = message.text.lower()
    skip = any(k in text for k in ["я хочу", "начать", "заявка", "кнопки", "продолжить"])
    if skip:
        return
    answer = await gpt_answer(message)
    await message.answer(answer)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
