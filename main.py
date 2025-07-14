import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))  # Твой Telegram user ID

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

# Шаги для заявки
class RequestForm(StatesGroup):
    name = State()
    bot_type = State()
    bot_task = State()
    budget = State()

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Привет 👋\nЯ — твой ассистент. Давай соберём заявку.\n\nКак к тебе обращаться?")
    await state.set_state(RequestForm.name)

@dp.message(RequestForm.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Какой бот тебе нужен или под какой бизнес?")
    await state.set_state(RequestForm.bot_type)

@dp.message(RequestForm.bot_type)
async def get_bot_type(message: Message, state: FSMContext):
    await state.update_data(bot_type=message.text)
    await message.answer("Что бот должен уметь или делать?")
    await state.set_state(RequestForm.bot_task)

@dp.message(RequestForm.bot_task)
async def get_bot_task(message: Message, state: FSMContext):
    await state.update_data(bot_task=message.text)
    await message.answer("Есть примерный бюджет? Или пока не решил?")
    await state.set_state(RequestForm.budget)

@dp.message(RequestForm.budget)
async def get_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    data = await state.get_data()

    # Собираем заявку
    text = (
        "📬 <b>Новая заявка от клиента</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"📦 Бот: {data['bot_type']}\n"
        f"🛠 Задачи: {data['bot_task']}\n"
        f"💰 Бюджет: {data['budget']}\n"
        f"🆔 Telegram ID: <code>{message.from_user.id}</code>"
    )
    # Отправка владельцу
    await bot.send_message(chat_id=OWNER_ID, text=text)

    await message.answer("✅ Спасибо! Я всё записал и передал. Мы свяжемся с тобой в ближайшее время.")
    await state.clear()

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
