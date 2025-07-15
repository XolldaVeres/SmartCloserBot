from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import asyncio
import logging
import os
import openai

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

openai.api_key = OPENAI_API_KEY

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    contacts = State()

@dp.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    photo_path = "images/photo1.jpg"
    text = (
        "👋 Добро пожаловать, сэр!\n\n"
        "Я — <b>Элиан</b>, ваш интеллектуальный Telegram-ассистент 🤖\n"
        "Помогаю собирать заявки, отвечаю на вопросы и веду клиентов как профессионал 🧠✨\n\n"
        "📌 Нажмите кнопку, чтобы оставить заявку или задать вопрос. Я всегда рядом."
    )
    kb = InlineKeyboardBuilder()
    kb.button(text="📩 Оставить заявку", callback_data="start_form")
    kb.button(text="🤖 Задать вопрос", callback_data="ask_ai")
    try:
        photo = InputFile(photo_path)
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb.as_markup())
    except Exception:
        await message.answer(text + "\n⚠️ (фото не загрузилось)")

@dp.callback_query(F.data == "start_form")
async def ask_name(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("📛 Как вас зовут или как называется проект? (пример: Иван / Юрист)")
    await state.set_state(Form.name)

@dp.message(Form.name)
async def ask_service(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🔧 Что нужно сделать? (пример: сайт / реклама / дизайн)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def ask_price(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("💰 Какой бюджет планируете? (пример: до 30 000 ₽)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def ask_deadline(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("⏰ В какие сроки нужно реализовать? (пример: 7–10 дней)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def ask_media(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📎 Прикрепите фото/видео/документы, если есть. Или напишите — 'нет'")
    await state.set_state(Form.media)

@dp.message(Form.media)
async def ask_contacts(message: Message, state: FSMContext):
    if message.photo or message.video or message.document:
        await state.update_data(media=message)
    else:
        await state.update_data(media="нет")
    await message.answer("📞 Как с вами связаться? (пример: @username или +7...)")
    await state.set_state(Form.contacts)

@dp.message(Form.contacts)
async def finish(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    data = await state.get_data()
    text = (
        f"<b>Новая заявка от {data['name']}:</b>\n\n"
        f"🔧 Услуга: {data['service']}\n"
        f"💰 Бюджет: {data['price']}\n"
        f"⏰ Сроки: {data['deadline']}\n"
        f"📞 Контакт: {data['contacts']}"
    )
    try:
        if isinstance(data['media'], Message) and (data['media'].photo or data['media'].video or data['media'].document):
            await data['media'].send_copy(chat_id=OWNER_ID, caption=text)
        else:
            await bot.send_message(OWNER_ID, text)
    except Exception:
        await bot.send_message(OWNER_ID, f"{text}\n⚠️ Медиа не отправлено")

    await message.answer("✅ Заявка сохранена, сэр! Благодарю вас.")
    await state.clear()

@dp.callback_query(F.data == "ask_ai")
async def ask_ai_prompt(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✍️ Задайте свой вопрос, я подключу интеллект.")
    await state.set_state("awaiting_question")

@dp.message(F.state == "awaiting_question")
async def process_ai(message: Message, state: FSMContext):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": message.text}]
        )
        answer = response["choices"][0]["message"]["content"]
        await message.answer(answer)
    except Exception:
        await message.answer("⚠️ Произошла ошибка при подключении к ИИ")
    await state.clear()

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
