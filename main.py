import json
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, FSInputFile
from aiogram.enums import ParseMode
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import Router
from aiogram.filters import CommandStart
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

memory_path = "memory.json"
if not os.path.exists(memory_path):
    with open(memory_path, "w") as f:
        json.dump({}, f)

def load_memory():
    with open(memory_path, "r") as f:
        return json.load(f)

def save_memory(data):
    with open(memory_path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_keyboard():
    buttons = [
        ("📩 Оставить заявку", "leave_request"),
        ("🛠 Посмотреть функции", "functions"),
        ("💬 Почему это работает?", "why"),
        ("🏆 Истории успеха", "stories"),
        ("📌 Услуги", "services"),
        ("❤️ Отзывы", "feedback"),
        ("📞 Контакты", "contacts"),
        ("❓ Помощь", "help")
    ]
    builder = InlineKeyboardBuilder()
    for text, callback in buttons:
        builder.button(text=text, callback_data=callback)
    builder.adjust(2)
    return builder.as_markup()

@router.message(CommandStart())
async def start(message: types.Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    memory.setdefault(user_id, {"greeted": False, "interests": [], "client_name": message.from_user.first_name})
    save_memory(memory)

    text = f"<b>Привет, {message.from_user.first_name}!</b>\nРада видеть тебя! Чем могу помочь сегодня? 😊🌟\nЕсли что-то нужно, обращайся — всегда готова помочь!"
    photo = FSInputFile("images/photo2.jpg")
    await message.answer_photo(photo=photo, caption=text, reply_markup=get_keyboard())

@router.callback_query(F.data == "contacts")
async def contacts(call: types.CallbackQuery):
    await call.message.answer("📱 Telegram: @your_manager\n📞 Номер: 89990804597")

@router.callback_query(F.data == "feedback")
async def feedback(call: types.CallbackQuery):
    await call.message.answer("❤️ Отзывы наших клиентов:\n\n1. «Сервис на высоте!»\n2. «Бот помог продать за 3 дня!»")

@router.message(F.text)
async def handle_message(message: types.Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    user_data = memory.setdefault(user_id, {"greeted": False, "interests": [], "client_name": message.from_user.first_name})

    text = message.text.lower()
    interests = user_data["interests"]

    if not user_data["greeted"]:
        user_data["greeted"] = True
        await message.answer(f"Привет, {user_data['client_name']}! У меня всё отлично, как у пирата на своём корабле! Готова помочь с чем угодно. 😊")
    elif any(word in text for word in ["что я люблю", "напомни", "что нравится"]):
        if interests:
            await message.answer(f"Ты рассказывал(а), что любишь: {', '.join(interests)} 🧡")
        else:
            await message.answer("Ты пока не делился интересами. Расскажешь, что тебе нравится?")
    else:
        new_interest = message.text.strip()
        if new_interest and new_interest not in interests:
            interests.append(new_interest)
            await message.answer(f"Запомню, что ты любишь: {new_interest} 🤗")

    memory[user_id] = user_data
    save_memory(memory)

dp.include_router(router)

if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))
