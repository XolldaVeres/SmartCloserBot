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
import random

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
    name = message.from_user.first_name
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{hbold(f'✨ Привет, {name}!')} Я — <b>Элиан</b>, Telegram‑ассистент для бизнеса 💌\n\n"
        "Я умею:\n"
        "• Обрабатывать заявки без выходных\n"
        "• Презентовать ваш продукт красиво\n"
        "• Общаться как человек 🤖\n"
        "• Автоматизировать рутину\n"
        "• Адаптироваться под ваш стиль и задачи\n\n"
        "Моя задача — сделать так, чтобы ваши клиенты сказали: «Вау!» 🤍\n\n"
        "Просто выберите пункт ниже или напишите мне прямо сейчас 😊"
    )
    await bot.send_photo(chat_id=message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам можно обращаться?\n(Пример: Анна, Илья, команда «Альфа»)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Чем вы занимаетесь?\n(Кратко: ниша, проект, услуга или идея)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что хотите от бота?\n(Цель: заявки, продажи, ИИ‑чат, автоматизация и т.д.)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции хотите?\n(Примеры: кнопки, анкета, CRM, автоответы, интеграции)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Где с вами связаться?\n(Укажите Telegram, телефон, сайт или почту)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Хотите прикрепить пример, идею или просто подробнее описать задачу?\n(Можете написать текстом, фото, видео или голосом)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Заявка отправлена — я передам всё человеку и мы скоро с вами свяжемся 💖")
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

# === Вежливый fallback с обращением по имени ===
@dp.message()
async def fallback(message: Message):
    name = message.from_user.first_name
    replies = [
        f"{name}, я с вами 🧠 Просто напишите, что нужно — и я постараюсь помочь.",
        f"Хорошо, {name}, я всё читаю. Хотите обсудим ваш проект?",
        f"Рада вас видеть, {name}! Чем могу быть полезна?",
        f"Я здесь и слушаю, {name} 💬 Можете задать любой вопрос."
    ]
    await message.answer(random.choice(replies))

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
