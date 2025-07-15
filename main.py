import logging
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.types import FSInputFile, Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
client = OpenAI(api_key=OPENAI_API_KEY)

logging.basicConfig(level=logging.INFO)


class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    link = State()
    contact = State()


@dp.message(F.text.lower() == "/start")
async def start(message: Message, state: FSMContext):
    text = (
        "<b>🤖 SmartCloser — умный ассистент-продавец</b>\n\n"
        "Готов принять заявку, ответить на вопросы или просто пообщаться. "
        "Я подаю информацию так, чтобы клиенту было удобно и приятно покупать 😎"
    )

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📩 Оставить заявку")],
            [KeyboardButton(text="💬 Просто пообщаться")]
        ],
        resize_keyboard=True
    )

    try:
        photo = FSInputFile("images/photo1.jpg")
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    except Exception as e:
        await message.answer(text, reply_markup=kb)


@dp.message(F.text == "📩 Оставить заявку")
async def ask_name(message: Message, state: FSMContext):
    await state.set_state(Form.name)
    await message.answer("Как вас зовут? (например: Иван)")

@dp.message(Form.name)
async def ask_service(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.service)
    await message.answer("Что хотите заказать? (например: бот, сайт, дизайн)")

@dp.message(Form.service)
async def ask_price(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await state.set_state(Form.price)
    await message.answer("На какой бюджет рассчитываете? (например: 10 000 ₽)")

@dp.message(Form.price)
async def ask_deadline(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await state.set_state(Form.deadline)
    await message.answer("Какие сроки? (например: 5 дней)")

@dp.message(Form.deadline)
async def ask_media(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await state.set_state(Form.media)
    await message.answer("Можете прислать фото/видео или пропустите этот шаг.")

@dp.message(Form.media, F.content_type.in_({"photo", "video", "document"}))
async def save_media(message: Message, state: FSMContext):
    await state.update_data(media=message)
    await state.set_state(Form.link)
    await message.answer("Есть ли ссылка или соцсети? (можно пропустить)")

@dp.message(Form.media)
async def skip_media(message: Message, state: FSMContext):
    await state.set_state(Form.link)
    await message.answer("Есть ли ссылка или соцсети? (можно пропустить)")

@dp.message(Form.link)
async def ask_contact(message: Message, state: FSMContext):
    await state.update_data(link=message.text)
    await state.set_state(Form.contact)
    await message.answer("Как с вами связаться? (телефон, Telegram и т.д.)")

@dp.message(Form.contact)
async def finish(message: Message, state: FSMContext):
    data = await state.update_data(contact=message.text)
    await state.clear()

    text = (
        f"<b>📩 Новая заявка:</b>\n"
        f"👤 Имя: {data.get('name')}\n"
        f"🛠️ Услуга: {data.get('service')}\n"
        f"💰 Бюджет: {data.get('price')}\n"
        f"⏰ Сроки: {data.get('deadline')}\n"
        f"🔗 Ссылка: {data.get('link')}\n"
        f"📞 Контакты: {data.get('contact')}"
    )

    try:
        media = data.get("media")
        if media:
            await media.send_copy(chat_id=OWNER_ID, caption=text)
        else:
            await bot.send_message(chat_id=OWNER_ID, text=text)
    except:
        await bot.send_message(chat_id=OWNER_ID, text=text)

    await message.answer("Спасибо, заявка отправлена! 👍", reply_markup=ReplyKeyboardRemove())


@dp.message(F.text == "💬 Просто пообщаться")
async def handle_chat(message: Message):
    await message.answer("Задайте любой вопрос — я постараюсь ответить 🤖")


@dp.message()
async def handle_ai(message: Message):
    if len(message.text.strip()) < 3 or message.text.strip().isdigit():
        return await message.answer("❓ Уточните, пожалуйста, ваш вопрос.")
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": message.text}],
            temperature=0.8
        )
        answer = response.choices[0].message.content.strip()
        await message.answer(answer)
    except Exception as e:
        await message.answer("⚠️ Ошибка при получении ответа от ИИ.")


if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
