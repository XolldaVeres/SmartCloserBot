import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.markdown import hbold
from aiogram.enums import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

logging.basicConfig(level=logging.INFO)

# --- STATES ---
class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

# --- MARKUP ---
def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    photo = FSInputFile("images/Profile.png")
    text = (
        f"<b>✨ Здравствуйте, {hbold(message.from_user.full_name)}!</b>\n\n"
        f"Меня зовут Элиан, я ваш Telegram-ассистент 💌\n\n"
        f"Я умею:\n"
        f"• Отвечать клиентам 24/7\n"
        f"• Принимать заявки и передавать их вам 💖\n"
        f"• Презентовать услуги или бизнес\n"
        f"• Быстро реагировать и быть частью команды ❤️\n\n"
        f"Выберите, с чего хотите начать — или просто напишите мне 🥰"
    )
    await message.answer_photo(photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как я могу к вам обращаться?")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Какой у вас бизнес или ниша?")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Какой бот вам нужен и для чего? (напр. заявки, поддержка, база, автоворонка)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🛠️ Какие функции нужны? Пример: заявка, рассылка, автответ, CRM...")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Оставьте контакты для связи (Telegram, номер или сайт) 🧾")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Прикрепите фото, видео или файл (по желанию), и я передам всё 💌")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join([f"<b>{key.capitalize()}</b>: {value}" for key, value in data.items()])
    await message.answer("Спасибо! Я передала всё в команду 💖 Мы скоро свяжемся!")
    await bot.send_message(chat_id=OWNER_ID, text=f"<b>Новая заявка:</b>\n{result}")
    await state.clear()

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer(
        "✨ Возможности бота:\n"
        "• Автоприём заявок\n"
        "• Поддержка клиентов\n"
        "• CRM и таблицы\n"
        "• Рассылки, отчёты, квизы и др.\n\n"
        "Хочешь узнать больше? Напиши мне 💬"
    )
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @your_manager\n🌐 Сайт: your-landing.site")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    await call.message.answer("❤️ Отзывы клиентов скоро появятся!")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Напишите, если что-то непонятно. Я рядом!")
    await call.answer()

@dp.message()
async def fallback(message: Message):
    await message.answer(f"Привет, {message.from_user.full_name}! Я рядом — расскажи, чем могу быть полезна 🧠")

if __name__ == '__main__':
    import asyncio
    from aiogram import Router

    router = Router()
    dp.include_router(router)

    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
