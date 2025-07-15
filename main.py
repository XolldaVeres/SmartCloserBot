import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.utils.markdown import hbold
from aiogram.types import InputMediaPhoto
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import openai
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai.api_key = OPENAI_API_KEY

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    contact = State()

@dp.message(F.text == "/start")
async def start(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="zayavka")],
        [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask")],
        [InlineKeyboardButton(text="⭐ Отзывы", callback_data="reviews")],
        [InlineKeyboardButton(text="🖼 Фото", callback_data="photo")],
        [InlineKeyboardButton(text="📎 Контакты", url="https://t.me/CVmorion")],
    ])
    caption = "<b>🤖 SmartCloserBot</b>\n\n" \
              "Telegram-ассистент нового поколения:\n" \
              "• Отвечает за вас 24/7\n" \
              "• Представляет ваши услуги красиво\n" \
              "• Собирает заявки по шаблону\n" \
              "• Ведёт диалог как профессионал\n\n" \
              "🔥 Подходит для продаж, консультаций и автоматизации общения"
    await message.answer_photo(photo, caption=caption, reply_markup=kb)

@dp.callback_query(F.data == "faq")
async def send_faq(callback: CallbackQuery):
    await callback.message.answer("📌 Частые вопросы:\n— Какие типы ботов вы делаете?\n— За сколько времени готово?\n— Сколько стоит?\n\nВсе ответы — в диалоге, просто напишите.")

@dp.callback_query(F.data == "photo")
async def send_album(callback: CallbackQuery):
    media = [
        InputMediaPhoto(media=FSInputFile("images/photo1.jpg")),
        InputMediaPhoto(media=FSInputFile("images/photo2.jpg")),
    ]
    await callback.message.answer_media_group(media)

@dp.callback_query(F.data == "reviews")
async def send_reviews(callback: CallbackQuery):
    await callback.message.answer("⭐ Отзывы скоро будут добавлены.\nЕсли вы клиент — напишите свой отзыв!")

@dp.callback_query(F.data == "ask")
async def ask_question(callback: CallbackQuery):
    await callback.message.answer("❓ Просто напишите ваш вопрос сообщением, и я с радостью отвечу.")

@dp.callback_query(F.data == "zayavka")
async def request_zayavka(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут?")
    await state.set_state(Form.name)

@dp.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Какой бот вам нужен? (например: бот-ассистент, бот-рассылка, бот для Instagram)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какая ожидаемая цена? (например: 10 000 ₽)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("До какого срока нужно сделать? (например: до 20 июля)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Можете прислать фото или видео (по желанию)?")
    await state.set_state(Form.media)

@dp.message(Form.media)
async def get_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    await message.answer("Оставьте контакт для связи (телефон, Telegram или ссылка)")
    await state.set_state(Form.contact)

@dp.message(Form.contact)
async def get_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    data = await state.get_data()
    text = f"<b>📥 Новая заявка:</b>\n\n" \
           f"👤 Имя: {data['name']}\n" \
           f"🧩 Услуга: {data['service']}\n" \
           f"💰 Бюджет: {data['price']}\n" \
           f"📅 Срок: {data['deadline']}\n" \
           f"🖼 Фото/видео: {data['media']}\n" \
           f"📞 Контакт: {data['contact']}"
    await bot.send_message(OWNER_ID, text)
    await message.answer("Спасибо! Заявка отправлена ✅")
    await state.clear()

@dp.message()
async def handle_ai(message: Message):
    if message.from_user.id == OWNER_ID:
        return
    prompt = (
        f"Ты — Элиан, женский Telegram-ассистент. "
        f"Пиши тепло и уважительно, но по делу. Клиент спрашивает: «{message.text}». "
        f"Ответь красиво, кратко, добавь смайлики и предложи помощь или заявку."
    )
    try:
        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты ведёшь диалог с клиентом и подталкиваешь его к заказу Telegram-бота."},
                {"role": "user", "content": prompt}
            ]
        )
        await message.answer(completion.choices[0].message["content"].strip())
    except Exception as e:
        logging.error(e)
        await message.answer("⚠️ Что-то пошло не так. Попробуйте ещё раз.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
