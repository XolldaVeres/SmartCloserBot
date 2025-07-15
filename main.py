# main.py
import logging
import os
from aiogram import Bot, Dispatcher, Router, types
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.markdown import hbold
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

class Form(StatesGroup):
    asking_bot_type = State()
    asking_functions = State()
    asking_contacts = State()
    asking_files = State()

@router.message(commands=['start'])
async def start(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        f"<b>Элиан</b> — Telegram-ассистент нового поколения ✨\n"
        f"• Отвечаю на вас 24/7\n"
        f"• Презентую ваш продукт с обаянием\n"
        f"• Собираю заявки по умному шаблону\n"
        f"• Общаюсь как нежная, умная девушка\n\n"
        f"Подхожу для: продаж, консультаций и автоматизации общения \ud83d\udca1"
    )
    await message.answer_photo(photo=photo, caption=caption)

@router.message(lambda msg: "заявк" in msg.text.lower())
async def ask_bot_type(message: Message, state: FSMContext):
    await state.set_state(Form.asking_bot_type)
    await message.answer("Какой бот вам нужен? Например: <i>ассистент, заявки, рассылка</i> ")

@router.message(Form.asking_bot_type)
async def ask_functions(message: Message, state: FSMContext):
    await state.update_data(bot_type=message.text)
    await state.set_state(Form.asking_functions)
    await message.answer("Какие функции нужны? Например: <i>обработка заявок, FAQ, кнопки</i>")

@router.message(Form.asking_functions)
async def ask_contacts(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.asking_contacts)
    await message.answer("Оставьте контакт: <i>телеграм / телефон / сайт</i>")

@router.message(Form.asking_contacts)
async def ask_files(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.asking_files)
    await message.answer("Есть ли материалы? <i>Фото, видео, документы</i> (если нет, напишите 'нет')")

@router.message(Form.asking_files)
async def finish_request(message: Message, state: FSMContext):
    await state.update_data(files=message.text)
    data = await state.get_data()

    text = (
        f"\ud83d\udd39 <b>Новая заявка</b> от @{message.from_user.username or message.from_user.id}:\n"
        f"<b>\u2022 Тип бота:</b> {data['bot_type']}\n"
        f"<b>\u2022 Функции:</b> {data['functions']}\n"
        f"<b>\u2022 Контакт:</b> {data['contacts']}\n"
        f"<b>\u2022 Материалы:</b> {data['files']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await message.answer("\u2728 Спасибо, я передала информацию! Свяжемся в ближайшее время.")
    await state.clear()

@router.message()
async def fallback(message: Message):
    user = message.from_user.first_name
    await message.reply(f"{user}, я здесь чтобы помочь. Хочешь оставить заявку? Напиши <b>заявка</b> ❤\ufe0f")

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    import asyncio

    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
