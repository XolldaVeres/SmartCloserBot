import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (Message, FSInputFile,
                           InlineKeyboardButton, InlineKeyboardMarkup)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.markdown import hbold
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

# === Состояния опроса ===
class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

# === Меню с инлайн-кнопками ===
def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold('✨ Привет, ' + message.from_user.first_name + '!')} Я — Элиан, ваш Telegram‑ассистент 💌\n\n"
        "Я умею:\n"
        "• Принимать заявки 24/7\n"
        "• Презентовать услуги\n"
        "• Быть живой частью вашей команды 🙌\n\n"
        "Выберите ниже — или просто напишите мне 😊"
    )
    await bot.send_photo(chat_id=message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам можно обращаться?")
    await call.answer()

# === Опрос заявки ===
@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Какая у вас ниша или бизнес?")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Какой бот нужен и для чего? (например, заявки, воронка, ИИ‑поддержка)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🛠️ Какие функции нужны? Например: автоответ, рассылка, CRM...")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Контакты для связи: Telegram, номер, сайт...")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Прикрепите фото/видео или просто опишите чуть подробнее (по желанию)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k,v in data.items())
    await message.answer("✅ Спасибо! Заявка отправлена — скоро с вами свяжутся 💖")
    await bot.send_message(chat_id=OWNER_ID, text=f"<b>Новая заявка:</b>\n{result}")
    await state.clear()

# === Обработка инлайн-кнопок ===
@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer(
        "✨ Возможности бота:\n"
        "• Авто‑приём заявок\n"
        "• CRM и база\n"
        "• Рассылки и напоминания\n"
        "• Отчёты, квизы, воронки\n\n"
        "Хочешь что-то конкретное? Напиши мне 💬"
    )
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @your_manager\n🌐 Сайт: your-landing.site")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    await call.message.answer("❤️ Отзывы клиентов появятся скоро!")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то не ясно — напиши мне. Я рядом!")
    await call.answer()

# === Вежливый fallback ===
@dp.message()
async def fallback(message: Message):
    await message.answer(f"Привет, {hbold(message.from_user.first_name)}! Я рядом — расскажи, чем могу быть полезна 🧠")

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
