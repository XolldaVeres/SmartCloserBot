import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, FSInputFile, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import Router
from aiogram.enums.dice_emoji import DiceEmoji
from aiogram.types.input_file import BufferedInputFile
from aiohttp import ClientSession

BOT_TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

class Form(StatesGroup):
    name = State()
    business = State()
    purpose = State()
    functions = State()
    contacts = State()
    media = State()

start_buttons = [
    [
        types.InlineKeyboardButton(text="📝 Оставить заявку", callback_data="form"),
        types.InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="functions")
    ],
    [
        types.InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
        types.InlineKeyboardButton(text="❤️ Отзывы", callback_data="reviews")
    ],
    [
        types.InlineKeyboardButton(text="❓ Помощь", callback_data="help")
    ]
]

@router.message(F.text.lower().in_({"/start"}))
async def start(message: Message, state: FSMContext):
    photo = FSInputFile("images/photo2.jpg")
    kb = types.InlineKeyboardMarkup(inline_keyboard=start_buttons)
    text = (
        f"<b>✨ Здравствуйте, {message.from_user.first_name}!</b>\n\n"
        "Меня зовут Элиан, я ваш Telegram-ассистент 💌\n"
        "Я умею:\n"
        "- Отвечать клиентам 24/7\n"
        "- Принимать заявки и передавать их вам 💖\n"
        "- Представлять услуги или бизнес\n"
        "- Быстро реагировать и быть вашей командой ❤️‍🔥\n\n"
        "Выберите, с чего хотите начать... или просто напишите мне 🥰"
    )
    await message.answer_photo(photo, caption=text, reply_markup=kb)

@router.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("❤️ Как я могу к вам обращаться?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🧭 Какой у вас бизнес или ниша?")
    await state.set_state(Form.business)

@router.message(Form.business)
async def process_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await message.answer("🔍 Какой бот вам нужен и для чего? (например, заявки, поддержка, база)")
    await state.set_state(Form.purpose)

@router.message(Form.purpose)
async def process_purpose(message: Message, state: FSMContext):
    await state.update_data(purpose=message.text)
    await message.answer("🛠️ Какие функции нужны? Пример: заявка, рассылка, автoответ, CRM ...")
    await state.set_state(Form.functions)

@router.message(Form.functions)
async def process_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await message.answer("📞 Оставьте контакты для связи (Telegram, номер или сайт) 🕊")
    await state.set_state(Form.contacts)

@router.message(Form.contacts)
async def process_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await message.answer("📎 Прикрепите фото, видео или файлы (по желанию), и я передам всё 💌")
    await state.set_state(Form.media)

@router.message(Form.media)
async def process_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    summary = (
        f"📩 Новая заявка от {data['name']}\n"
        f"Бизнес: {data['business']}\n"
        f"Назначение: {data['purpose']}\n"
        f"Функции: {data['functions']}\n"
        f"Контакты: {data['contacts']}\n"
        f"Дополнительно: {data['media']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=summary)
    await message.answer("💖 Спасибо! Я передала всё в команду ✨ Мы скоро свяжемся!")
    await state.clear()

@router.callback_query(F.data == "functions")
async def show_functions(callback: CallbackQuery):
    await callback.message.answer("📌 Я умею:\n- Принимать заявки\n- Отвечать на вопросы\n- Представлять ваш бизнес\n- Работать 24/7\n- Отправлять рассылки и напоминания")

@router.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery):
    await callback.message.answer("📱 Связь со мной: https://t.me/SmartCloser1sBot")

@router.callback_query(F.data == "reviews")
async def show_reviews(callback: CallbackQuery):
    await callback.message.answer("❤️ Отзывы скоро появятся! Спасибо за интерес!")

@router.callback_query(F.data == "help")
async def help_handler(callback: CallbackQuery):
    await callback.message.answer("❓ Напишите мне, если что-то непонятно. Я рядом! 💖")

@router.message()
async def fallback(message: Message):
    if "заявка" in message.text.lower():
        await form_start(message, state=dp.storage)
    else:
        await message.answer("Если хочешь оставить заявку — напиши 'заявка' 😊")

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    import asyncio
    
    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
