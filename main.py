import logging
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import openai

# Настройки
logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# Состояния
class Form(StatesGroup):
    start = State()

# Приветствие и презентация
@dp.message(F.text, StateFilter(None))
async def presentation(message: Message, state: FSMContext):
    await state.set_state(Form.start)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Как это работает?", callback_data="how")],
        [InlineKeyboardButton(text="Покажи в деле", callback_data="demo")],
        [InlineKeyboardButton(text="Хочу себе такого!", callback_data="contact")],
    ])
    photo_url = "https://yourdomain.com/your_present_img.jpg"  # картинку позже добавим
    await message.answer(
        "<b>Привет! Я — Telegram-бот-продавец 🤖</b>\n\n"
        "Я покажу тебе, как можно продавать 24/7, автоматизировать общение и экономить деньги на менеджерах.\n\n"
        "⚡ За 60 секунд — готов?", reply_markup=kb
    )

@dp.callback_query(F.data == "how")
async def explain(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "📌 <b>Как работает бот:</b>\n\n"
        "1. Встречает клиента в Telegram\n"
        "2. Отвечает на вопросы\n"
        "3. Презентует продукт\n"
        "4. Убирает возражения\n"
        "5. Собирает заявку\n\n"
        "Ты получаешь тёплого клиента без лишнего шума."
    )

@dp.callback_query(F.data == "demo")
async def demo(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "👤 Клиент: Сколько стоит ваш курс?\n\n"
        "🤖 Бот: Привет! Курс стоит 4900₽, но сегодня действует скидка. Хочешь узнать подробности? 😊\n\n"
        "👤 Клиент: Да, расскажи!\n\n"
        "🤖 Бот: С удовольствием! Вот 3 причины, почему тебе стоит его взять: ...\n\n"
        "✨ И вот так — мягко и уверенно — мы ведём клиента к покупке."
    )

@dp.callback_query(F.data == "contact")
async def contact(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "📩 Напиши /start, чтобы получить консультацию или заказать себе такого же бота — под твой бизнес."
    )

# Вебхук
async def on_startup(dispatcher: Dispatcher, bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
app.on_startup.append(lambda _: on_startup(dp, bot))

if __name__ == "__main__":
    web.run_app(app, port=8080)
