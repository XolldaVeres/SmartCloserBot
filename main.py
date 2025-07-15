import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InputMediaPhoto
from aiogram import types
import aiohttp
import asyncio
import openai

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", 0))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, default=types.DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

logging.basicConfig(level=logging.INFO)

# --- Состояния ---
class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    photo = State()
    video = State()
    link = State()
    contact = State()

# --- Старт ---
@dp.message(F.text == "/start")
async def start(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="🚀 Оставить заявку", callback_data="form")
    builder.button(text="🤖 Что я умею?", callback_data="skills")
    builder.button(text="💬 Просто пообщаться", callback_data="chat")
    kb = builder.as_markup()

    photo_path = FSInputFile("images/photo1.jpg")
    text = (
        "<b>Привет, босс 👋</b>\n\n"
        "Я — <b>Элиан</b>, твой умный Telegram-ассистент.\n"
        "Собираю заявки, презентую услуги, веду диалог за тебя.\n\n"
        "<b>Умею:</b>\n"
        "✔️ Принимать заявки (имя, цена, сроки, контакты, фото/видео)\n"
        "✔️ Отвечать на вопросы клиентов\n"
        "✔️ Объяснять, чем ты полезен\n"
        "✔️ Продавать услуги и вести переписку\n"
        "✔️ Работать 24/7\n\n"
        "Хочешь попробовать? Нажми кнопку ниже 👇"
    )

    await message.answer_photo(photo=photo_path, caption=text, reply_markup=kb)

# --- Обработка кнопок ---
@dp.callback_query(F.data == "form")
async def form_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как к вам можно обращаться? (пример: Алексей)")
    await state.set_state(Form.name)
    await callback.answer()

@dp.callback_query(F.data == "skills")
async def skills(callback: types.CallbackQuery):
    await callback.message.answer("Я умею продавать, убеждать, собирать заявки, отвечать на вопросы и не забываю, кто главный — вы, босс.")
    await callback.answer()

@dp.callback_query(F.data == "chat")
async def chat(callback: types.CallbackQuery):
    await callback.message.answer("Задайте мне любой вопрос — постараюсь ответить 💬")
    await callback.answer()

# --- Сбор данных ---
@dp.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Что за услуга или проект? (пример: сделать сайт, настроить рекламу)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какая цена? (пример: 10 000₽)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Сроки? (пример: 5 дней, до конца месяца)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Пришлите фото (если есть). Или напишите 'нет'")
    await state.set_state(Form.photo)

@dp.message(Form.photo)
async def get_photo(message: Message, state: FSMContext):
    if message.photo:
        await state.update_data(photo=message.photo[-1].file_id)
    await message.answer("Пришлите видео (если есть). Или напишите 'нет'")
    await state.set_state(Form.video)

@dp.message(Form.video)
async def get_video(message: Message, state: FSMContext):
    if message.video:
        await state.update_data(video=message.video.file_id)
    await message.answer("Ссылка на ваш сайт или портфолио (если есть). Или напишите 'нет'")
    await state.set_state(Form.link)

@dp.message(Form.link)
async def get_link(message: Message, state: FSMContext):
    await state.update_data(link=message.text)
    await message.answer("Контакт для связи: Telegram или телефон")
    await state.set_state(Form.contact)

@dp.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()

    text = (
        f"<b>📥 Новая заявка:</b>\n"
        f"👤 Имя: {data.get('name')}\n"
        f"📌 Услуга: {data.get('service')}\n"
        f"💰 Цена: {data.get('price')}\n"
        f"⏱ Сроки: {data.get('deadline')}\n"
        f"🌐 Ссылка: {data.get('link')}\n"
        f"☎️ Контакт: {data.get('contact')}"
    )

    await message.answer("✅ Спасибо! Заявка принята. Мы скоро свяжемся с вами.")

    if OWNER_ID:
        await bot.send_message(chat_id=OWNER_ID, text=text)
        if data.get("photo"):
            await bot.send_photo(chat_id=OWNER_ID, photo=data.get("photo"))
        if data.get("video"):
            await bot.send_video(chat_id=OWNER_ID, video=data.get("video"))

    await state.clear()

# --- AI-ответы ---
@dp.message()
async def ai_response(message: Message):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-3.5-turbo",
                    "messages": [
                        {"role": "system", "content": "Ты умный Telegram-ассистент по имени Элиан. Отвечай тепло, уверенно и по делу. Клиент — босс."},
                        {"role": "user", "content": message.text}
                    ]
                }
            ) as resp:
                result = await resp.json()
                reply = result["choices"][0]["message"]["content"]
                await message.reply(reply)
    except Exception as e:
        await message.reply("🤖 Не удалось получить ответ. Попробуй переформулировать вопрос.")

# --- Запуск ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
