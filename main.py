import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode, DefaultBotProperties
from aiogram.types import InputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram import executor
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

# Клавиатура
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📌 Частые вопросы")],
        [KeyboardButton(text="📥 Оставить заявку")],
        [KeyboardButton(text="❓ Задать вопрос")],
        [KeyboardButton(text="🌟 Отзывы"), KeyboardButton(text="📸 Фото")],
        [KeyboardButton(text="📇 Контакты")],
    ],
    resize_keyboard=True
)

# Состояния
class Form(StatesGroup):
    name = State()
    question = State()

@dp.message_handler(commands=["start"])
async def start(message: types.Message):
    photo = InputFile("images/photo2.jpg")
    await bot.send_photo(
        message.chat.id,
        photo=photo,
        caption=(
            f"<b>Здравствуйте, {message.from_user.first_name} 🌷</b>\n"
            "Я — <b>Элиан</b>, ваша персональная Telegram-ассистентка 🤖\n\n"
            "✨ Что я умею:\n"
            "• Представлять услуги красиво\n"
            "• Отвечать клиентам 24/7\n"
            "• Собирать заявки по шаблону\n"
            "• Вести себя с уважением и теплотой\n\n"
            "Выберите, что вам нужно 👇"
        ),
        reply_markup=menu
    )

@dp.message_handler(lambda msg: msg.text == "📌 Частые вопросы")
async def faq(msg: types.Message):
    await msg.answer("📌 Вопросы, которые часто задают:\n— Сколько стоит бот?\n— За сколько времени готов?\n— Что входит в разработку?")

@dp.message_handler(lambda msg: msg.text == "📸 Фото")
async def photos(msg: types.Message):
    await bot.send_photo(msg.chat.id, InputFile("images/photo2.jpg"), caption="Вот я — Элиан 😌")

@dp.message_handler(lambda msg: msg.text == "📇 Контакты")
async def contacts(msg: types.Message):
    await msg.answer("📞 Связь с разработчиком: @santafecode")

@dp.message_handler(lambda msg: msg.text == "❓ Задать вопрос")
async def ask_question(msg: types.Message):
    await msg.answer("Задайте ваш вопрос — я вас внимательно слушаю 💬")

@dp.message_handler(lambda msg: msg.text == "🌟 Отзывы")
async def reviews(msg: types.Message):
    await msg.answer("Скоро появятся свежие отзывы 🌟")

@dp.message_handler(lambda msg: msg.text == "📥 Оставить заявку")
async def start_request(msg: types.Message, state: FSMContext):
    await state.set_state(Form.name)
    await msg.answer("📝 Напишите, пожалуйста, как вас зовут:")

@dp.message_handler(state=Form.name)
async def process_name(msg: types.Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(Form.question)
    await msg.answer("✨ А теперь опишите, что вы хотите автоматизировать или создать:")

@dp.message_handler(state=Form.question)
async def process_question(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    await bot.send_message(
        OWNER_ID,
        f"📥 Новая заявка от {data['name']}:\n{msg.text}"
    )
    await msg.answer("Спасибо, ваша заявка отправлена. Разработчик скоро свяжется 💌")
    await state.clear()

@dp.message_handler()
async def fallback(msg: types.Message):
    await msg.answer("Выберите, пожалуйста, пункт из меню 👇 Или напишите подробнее ✨")

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
