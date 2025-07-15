# main.py

import logging
import os
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.utils.markdown import hbold
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

logging.basicConfig(level=logging.INFO)

class Form(StatesGroup):
    name = State()
    bot_type = State()
    functions = State()
    niche = State()
    deadline = State()
    materials = State()
    contact = State()

@router.message(F.text.lower() == "заявка")
async def start_form(message: Message, state: FSMContext):
    await message.answer("❤️ Как я могу к вам обращаться?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🤖 Какой бот вам нужен и для чего?\nНапример: Бот для Instagram, заявки, техподдержка...")
    await state.set_state(Form.bot_type)

@router.message(Form.bot_type)
async def process_bot_type(message: Message, state: FSMContext):
    await state.update_data(bot_type=message.text)
    await message.answer("🔧 Какие функции вам нужны?\nПример: автоответ, ИИ, CRM, оплата, рассылка...")
    await state.set_state(Form.functions)

@router.message(Form.functions)
async def process_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await message.answer("🏷 Для какой ниши или бизнеса?\nНапример: образование, салоны, курсы...")
    await state.set_state(Form.niche)

@router.message(Form.niche)
async def process_niche(message: Message, state: FSMContext):
    await state.update_data(niche=message.text)
    await message.answer("📆 Когда вы хотите запустить проект?\nНапример: в течение недели")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def process_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📎 Есть ли материалы или пожелания? Логотип, цвет, ссылки...")
    await state.set_state(Form.materials)

@router.message(Form.materials)
async def process_materials(message: Message, state: FSMContext):
    await state.update_data(materials=message.text)
    await message.answer("📲 Контакт для связи (если хотите): Telegram, WhatsApp...")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def process_contact(message: Message, state: FSMContext):
    user_data = await state.update_data(contact=message.text)
    summary = "\n".join([f"<b>{key.capitalize()}</b>: {value}" for key, value in user_data.items()])
    await message.answer(f"📩 <b>Заявка получена!</b>\n\n{summary}\n\nМы свяжемся с вами 💌")
    await bot.send_message(OWNER_ID, f"🆕 Новая заявка от @{message.from_user.username or message.from_user.full_name}:\n\n{summary}")
    await state.clear()

@router.message()
async def fallback(message: Message):
    name = message.from_user.full_name
    await message.answer(f"Привет, {name}! Я рядом — расскажи, чем могу быть полезна 💫")

if __name__ == '__main__':
    import asyncio
    from aiogram import Dispatcher
    
    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
