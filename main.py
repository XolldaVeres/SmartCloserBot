# main.py

import os, logging, asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, ContentType
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
import openai
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

class Form(StatesGroup):
    business_type = State()
    bot_goal = State()
    contact = State()

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    caption = (
        "<b>Элиан</b> — ваш теплый и умный Telegram-ассистент 💌\n\n"
        "⭐ Я помогу вам:\n"
        "– Красиво презентовать бизнес\n"
        "– Отвечать 24/7 на заявки\n"
        "– Собрать контакт и всё упростить\n\n"
        "Чтобы начать, напишите <b>заявка</b> и я всё спрошу."
    )
    await message.answer_photo(photo, caption=caption)

@dp.message(F.text.regexp(r"заявк"))
async def start_form(message: Message, state: FSMContext):
    await state.set_state(Form.business_type)
    await message.answer("1️⃣ Расскажите, к какому бизнесу нужен бот? (напр.: интернет-магазин, курс, сервис)")

@dp.message(Form.business_type)
async def form_step_1(message: Message, state: FSMContext):
    await state.update_data(business_type=message.text)
    await state.set_state(Form.bot_goal)
    await message.answer("2️⃣ Какие задачи бот должен решать? (напр.: принимать заявки, вести диалог, FAQ)")

@dp.message(Form.bot_goal)
async def form_step_2(message: Message, state: FSMContext):
    await state.update_data(bot_goal=message.text)
    await state.set_state(Form.contact)
    await message.answer("3️⃣ Как с вами связаться? (Telegram @, телефон или email)")

@dp.message(Form.contact)
async def form_complete(message: Message, state: FSMContext):
    data = await state.update_data(contact=message.text).get_data()
    summary = (
        f"<b>📌 Заявка с сайта</b>\n"
        f"🏢 Бизнес: {data['business_type']}\n"
        f"🎯 Задачи: {data['bot_goal']}\n"
        f"📱 Контакт: {data['contact']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=summary)
    await message.answer("✅ Отлично, я передала информацию! В ближайшее время с вами свяжутся ❤️")
    await state.clear()

@dp.message()
async def fallback(message: Message):
    user = message.from_user.first_name or ""
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": message.text}],
            max_tokens=60, temperature=0.7
        )
        answer = resp.choices[0].message.content
        await message.answer(answer)
    except Exception:
        await message.answer(f"{user}, чтобы оставить заявку напишите 'заявка', или просто спросите что угодно 😊")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
