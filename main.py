# main.py

import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.utils.markdown import hbold
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Инициализация
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
logging.basicConfig(level=logging.INFO)


# Состояния для формы заявки
class Form(StatesGroup):
    business_type = State()
    bot_goal = State()
    contact = State()


# Команда /start
@dp.message(F.text == "/start")
async def start_handler(message: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"<b>SmartCloserBot</b>\n\n"
        f"🤖 Я — Элиан, твой Telegram-ассистент нового поколения.\n"
        f"✨ Отвечаю вместо тебя 24/7\n"
        f"🎯 Собираю заявки, веду диалог и красиво оформляю ответы\n"
        f"💼 Подойду для продаж, консультаций, автоматизации общения\n\n"
        f"🔻 Нажми кнопку 'Оставить заявку' — я всё спрошу сама!"
    )
    await bot.send_photo(chat_id=message.chat.id, photo=photo, caption=text)


# Кнопка "Оставить заявку"
@dp.message(F.text.lower().startswith("оставить заявку"))
async def request_form(message: Message, state: FSMContext):
    await message.answer("💬 Расскажи, для какого бизнеса ты хочешь бота? (например: магазин одежды, SMM, курсы и т.д.)")
    await state.set_state(Form.business_type)


@dp.message(Form.business_type)
async def form_step_1(message: Message, state: FSMContext):
    await state.update_data(business_type=message.text)
    await message.answer("🧠 Какие задачи будет выполнять бот? (например: собирать заявки, отвечать на вопросы, продавать)")
    await state.set_state(Form.bot_goal)


@dp.message(Form.bot_goal)
async def form_step_2(message: Message, state: FSMContext):
    await state.update_data(bot_goal=message.text)
    await message.answer("📞 Как с тобой связаться? (Телеграм @username или номер)")
    await state.set_state(Form.contact)


@dp.message(Form.contact)
async def form_complete(message: Message, state: FSMContext):
    data = await state.get_data()
    summary = (
        f"<b>📌 Новая заявка!</b>\n\n"
        f"🏢 Бизнес: {data['business_type']}\n"
        f"🎯 Задачи: {data['bot_goal']}\n"
        f"📱 Контакт: {data['contact']}"
    )
    await message.answer("🌟 Спасибо! Я передам заявку разработчику, он скоро свяжется с тобой.")
    await bot.send_message(chat_id=message.chat.id, text=summary)
    await state.clear()


# Обработка прочих сообщений — для "умных ответов"
@dp.message()
async def fallback(message: Message):
    await message.answer("✨ Я пока учусь, но скоро смогу отвечать умнее. А пока нажми на кнопку или задай вопрос ❤️")


# Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
