import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.types import ParseMode, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils import executor
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
import openai

# --- Переменные окружения ---
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = os.getenv("OWNER_ID")

# --- Настройка OpenAI (пока не используется, но готово) ---
openai.api_key = OPENAI_API_KEY

# --- Настройка Telegram бота ---
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot, storage=MemoryStorage())
logging.basicConfig(level=logging.INFO)

# --- FSM состояния ---
class Form(StatesGroup):
    name = State()
    question = State()

# --- Кнопки ---
start_kb = InlineKeyboardMarkup(row_width=2)
start_kb.add(
    InlineKeyboardButton(text="✨ Частые вопросы", callback_data="faq"),
    InlineKeyboardButton(text="📅 Оставить заявку", callback_data="apply"),
    InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask"),
    InlineKeyboardButton(text="📄 Кейсы", callback_data="cases")
)

# --- Команда /start ---
@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    photo_url = "https://chat.openai.com/c/6876886ff86481919a286870ee24320f/10fddca1-7d2e-4337-8209-3b1ed4669a16"
    await bot.send_photo(
        chat_id=message.chat.id,
        photo=photo_url,
        caption=(
            "<b>🤖 Приветствую вас, сэр. Я Элиан — ваш Telegram-ассистент с характером и заботой 💼</b>\n\n"
            "✨ Чем могу быть полезна:\n"
            "✅ Презентую ваши услуги 24/7\n"
            "✅ Собираю заявки и экономлю время\n"
            "✅ Слушаю и реагирую без капли усталости\n\n"
            "<i>Нажмите кнопку ниже, и я позабочусь обо всём 🧠</i>"
        ),
        parse_mode="HTML",
        reply_markup=start_kb
    )

# --- Частые вопросы ---
@dp.callback_query_handler(lambda c: c.data == 'faq')
async def faq_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer(
        "✨ <b>Частые вопросы:</b>\n"
        "• Какие боты ты создаёшь, Элиан?\n"
        "• За сколько времени можно получить результат?\n"
        "• Сколько стоит и от чего зависит?\n\n"
        "🌸 Напишите мне — я отвечу как подруга и профессионал 🤍"
    )

# --- Заявка ---
@dp.callback_query_handler(lambda c: c.data == 'apply')
async def apply_handler(callback_query: types.CallbackQuery):
    await Form.name.set()
    await callback_query.message.answer("👤 Как мне к вам обращаться?")

@dp.message_handler(state=Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await Form.next()
    await message.answer("📝 А теперь расскажите, чем я могу быть полезна?")

@dp.message_handler(state=Form.question)
async def process_question(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    name = user_data['name']
    question = message.text
    await message.answer(
        f"📥 <b>Заявка принята</b>\n"
        f"Имя: {name}\n"
        f"Запрос: {question}\n\n"
        "🔔 Я сообщу разработчику, он скоро с вами свяжется. С теплом, Элиан 💌"
    )
    await state.finish()

# --- Вопрос вручную ---
@dp.callback_query_handler(lambda c: c.data == 'ask')
async def ask_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer("✍️ Напишите ваш вопрос, я постараюсь на него ответить (или передать разработчику).")

# --- Кейсы ---
@dp.callback_query_handler(lambda c: c.data == 'cases')
async def cases_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📂 <b>Примеры проектов:</b>\n"
        "• Telegram-бот для заявок\n"
        "• Ассистент для бизнеса\n"
        "• Автоответчик с интеграцией\n\n"
        "Хотите такой же? Жду вашей заявки 💼")

# --- Обработка текста вне сценария ---
@dp.message_handler()
async def fallback(message: types.Message):
    await message.answer("🤖 Простите, сэр. Я понимаю только команды с кнопок. Напишите /start, чтобы мы начали заново. Ваша Элиан 🦋")

# --- Запуск бота ---
if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
