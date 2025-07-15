from aiogram import Bot, Dispatcher, types
from aiogram.types import ParseMode, ReplyKeyboardRemove
from aiogram.utils import executor
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.filters import Text
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
import logging
import os

TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(bot, storage=MemoryStorage())
logging.basicConfig(level=logging.INFO)

class Form(StatesGroup):
    name = State()
    question = State()

start_kb = InlineKeyboardMarkup(row_width=2)
start_kb.add(
    InlineKeyboardButton(text="✨ Частые вопросы", callback_data="faq"),
    InlineKeyboardButton(text="📅 Оставить заявку", callback_data="apply"),
    InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask"),
    InlineKeyboardButton(text="📄 Кейсы", callback_data="cases")
)

@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    await message.answer(
        "<b>🤖 Элиан к вашим услугам, сэр.</b>\n"
        "Я — Telegram-ассистент нового поколения, работаю 24/7 и знаю, как упростить ваш бизнес.\n\n"
        "✅ Помогаю привлекать клиентов и презентовать услуги красиво\n"
        "✅ Собираю заявки в понятном виде\n"
        "✅ Экономлю ваше время, заменяя рутинные переписки\n\n"
        "<i>Нажмите одну из кнопок ниже, и мы начнём — я всё организую 🧰</i>",
        reply_markup=start_kb
    )

@dp.callback_query_handler(lambda c: c.data == 'faq')
async def faq_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer(
        "<b>✨ Частые вопросы:</b>\n"
        "• Какие типы ботов вы делаете?\n"
        "• За сколько времени готово?\n"
        "• Сколько стоит?\n\n"
        "Напишите мне в диалог или оставьте заявку — я всё расскажу подробно, сэр 🪬")

@dp.callback_query_handler(lambda c: c.data == 'apply')
async def apply_handler(callback_query: types.CallbackQuery):
    await Form.name.set()
    await callback_query.message.answer("👤 Представьтесь, пожалуйста. Как вас зовут?")

@dp.message_handler(state=Form.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await Form.next()
    await message.answer("✍️ Опишите, пожалуйста, ваш запрос или цель.")

@dp.message_handler(state=Form.question)
async def process_question(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    name = user_data['name']
    question = message.text
    await message.answer(
        f"📄 <b>Заявка принята</b>\n"
        f"Имя: {name}\n"
        f"Запрос: {question}\n\n"
        "🚀 Спасибо! Я передам всё разработчику. Он свяжется с вами в ближайшее время, сэр."
    )
    await state.finish()

@dp.callback_query_handler(lambda c: c.data == 'ask')
async def ask_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer("Вы можете задать вопрос прямо в чат — я постараюсь ответить, сэр ✨")

@dp.callback_query_handler(lambda c: c.data == 'cases')
async def cases_handler(callback_query: types.CallbackQuery):
    await callback_query.message.answer("🌟 <b>Примеры кейсов:</b>\n\n"
                                  "• Бот-презентация с заявками\n"
                                  "• Telegram-ассистент для консультаций\n"
                                  "• Автоответчик с интеграцией таблиц\n\n"
                                  "Хотите такой же или лучше — оставьте заявку 📅")

@dp.message_handler()
async def fallback(message: types.Message):
    await message.answer("🤖 Простите, сэр, я пока понимаю только команды с кнопок или в рамках заявки. Нажмите /start, чтобы начать сначала. ")

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
