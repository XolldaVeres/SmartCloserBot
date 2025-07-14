import logging
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart
from dotenv import load_dotenv
import openai

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))  # ← добавь в Railway переменную: OWNER_ID=123456789
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
logging.basicConfig(level=logging.INFO)


class Form(StatesGroup):
    step1 = State()
    step2 = State()
    step3 = State()
    step4 = State()
    step5 = State()
    step6 = State()


@dp.message(CommandStart())
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer_photo(
        photo=FSInputFile("images/photo1.jpg"),
        caption="👋 Привет! Я бот, который помогает продавать услуги красиво и понятно.\n\nОтвечай по шагам — я всё сам оформлю.\nЕсли не знаешь, что написать — я подскажу! 🧠\n\nНапиши <b>готово</b>, чтобы начать."
    )
    await state.set_state(Form.step1)


@dp.message(Form.step1)
async def step1(message: types.Message, state: FSMContext):
    await state.update_data(step1=message.text)
    await message.answer("1️⃣ Отлично, напиши чем ты занимаешься 👇")
    await state.set_state(Form.step2)


@dp.message(Form.step2)
async def step2(message: types.Message, state: FSMContext):
    await state.update_data(step2=message.text)
    await message.answer("2️⃣ Что ты хочешь от бота: заявки, примеры, ответы?")
    await state.set_state(Form.step3)


@dp.message(Form.step3)
async def step3(message: types.Message, state: FSMContext):
    await state.update_data(step3=message.text)
    await message.answer("3️⃣ Что для тебя важнее всего: доверие? скорость? стиль?")
    await state.set_state(Form.step4)


@dp.message(Form.step4)
async def step4(message: types.Message, state: FSMContext):
    await state.update_data(step4=message.text)
    await message.answer("4️⃣ Есть ли у тебя фото, видео, текст?")
    await state.set_state(Form.step5)


@dp.message(Form.step5)
async def step5(message: types.Message, state: FSMContext):
    await state.update_data(step5=message.text)
    await message.answer("5️⃣ Нужно ли, чтобы бот с ИИ помогал отвечать?")
    await state.set_state(Form.step6)


@dp.message(Form.step6)
async def step6(message: types.Message, state: FSMContext):
    await state.update_data(step6=message.text)
    data = await state.get_data()

    caption = (
        f"📩 <b>Новая заявка от @{message.from_user.username or message.from_user.first_name}:</b>\n"
        f"1. {data.get('step1')}\n"
        f"2. {data.get('step2')}\n"
        f"3. {data.get('step3')}\n"
        f"4. {data.get('step4')}\n"
        f"5. {data.get('step5')}\n"
        f"6. {data.get('step6')}"
    )

    try:
        await bot.send_message(chat_id=OWNER_ID, text=caption)
    except Exception as e:
        await message.answer("⚠️ Не удалось отправить заявку владельцу.")
        logging.error(f"Ошибка отправки владельцу: {e}")

    await message.answer("Спасибо! Я передал заявку. Мы свяжемся с тобой 📩")
    await state.clear()
