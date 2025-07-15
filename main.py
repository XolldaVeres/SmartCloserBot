import logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from openai import OpenAI
import os

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = os.getenv("OWNER_ID")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    contact = State()

@dp.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="Оставить заявку 💬", callback_data="apply")
    builder.button(text="Что я умею 🤖", callback_data="skills")
    builder.button(text="Просто пообщаться ☕", callback_data="talk")

    try:
        photo = InputFile("images/photo1.jpg")
        text = (
            "<b>Привет! Я — Элиан, ИИ-ассистент 🤖</b>\n\n"
            "Готова собрать всю информацию о вашем проекте 💼, помочь представить его красиво ✨,"
            " и сделать мощную подачу для клиентов и инвесторов.\n\n"
            "Нажмите кнопку ниже, чтобы начать! 👇"
        )
        await message.answer_photo(photo=photo, caption=text, reply_markup=builder.as_markup())
    except Exception as e:
        await message.answer("👋 Привет! Я — Элиан, ИИ-ассистент.\n\nГотова помочь с вашей задачей! 💡\n\nВыберите, с чего начнём:", reply_markup=builder.as_markup())

@dp.callback_query(F.data == "apply")
async def apply_start(callback, state: FSMContext):
    await callback.message.answer("Как вас зовут? (Например: Анна)")
    await state.set_state(Form.name)

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Какую услугу вы хотите? (Например: бот для приёма заявок на сайте)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def form_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какая примерная цена? (Например: до 15 тыс. рублей)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def form_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Какие сроки? (Например: 5 дней)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def form_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Прикрепите фото или видео проекта (если есть). Или напишите 'Нет'")
    await state.set_state(Form.media)

@dp.message(Form.media)
async def form_media(message: Message, state: FSMContext):
    await state.update_data(media=message.photo or message.text)
    await message.answer("Как с вами связаться? (телефон, Telegram, e-mail)")
    await state.set_state(Form.contact)

@dp.message(Form.contact)
async def form_done(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    text = (
        f"<b>Новая заявка от клиента:</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"💡 Услуга: {data.get('service')}\n"
        f"💰 Цена: {data.get('price')}\n"
        f"⏰ Сроки: {data.get('deadline')}\n"
        f"📎 Медиа: {'Прикреплено' if data.get('media') else 'Нет'}\n"
        f"📞 Контакт: {message.text}"
    )
    if OWNER_ID:
        await bot.send_message(chat_id=int(OWNER_ID), text=text)
    await message.answer("Спасибо! Ваша заявка отправлена 🎉")

@dp.callback_query(F.data == "skills")
async def show_skills(callback):
    await callback.message.answer(
        "✨ <b>Вот что я умею:</b>\n\n"
        "— Отвечать на любые вопросы с помощью ИИ 🤖\n"
        "— Подсказывать идеи, тексты, оформление 🧠\n"
        "— Собрать заявку, даже если вы не знаете с чего начать 📋\n"
        "— Уточнять и направлять клиента точно к цели 🎯\n\n"
        "Просто напишите мне — и я помогу 💬"
    )

@dp.callback_query(F.data == "talk")
async def ai_talk_start(callback):
    await callback.message.answer("Напишите свой вопрос или расскажите, что хотите — я постараюсь помочь ✨")

@dp.message()
async def ai_chat(message: Message):
    try:
        prompt = f"Ты — ИИ-ассистент Элиан. Пиши дружелюбно, с уважением, тепло и профессионально. Клиент задал: {message.text}"
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        await message.answer(response.choices[0].message.content)
    except Exception as e:
        logging.exception("Ошибка OpenAI")
        await message.answer("⚠️ Извините, не удалось получить ответ. Попробуйте позже.")

if __name__ == '__main__':
    import asyncio
    from aiogram import executor

    logging.basicConfig(level=logging.INFO)
    asyncio.run(dp.start_polling(bot))
