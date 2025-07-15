import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode, DefaultBotProperties
from aiogram.types import InputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import executor

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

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

@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message):
    photo = InputFile("images/photo2.jpg")
    await bot.send_photo(
        chat_id=message.chat.id,
        photo=photo,
        caption=(
            f"<b>Здравствуйте, {message.from_user.first_name or 'гость'} 🌹</b>\n"
            "Я — <b>Элиан</b>, Telegram-ассистентка нового поколения 💫\n\n"
            "✨ Что я умею:\n"
            "• Отвечаю быстро и вежливо 24/7\n"
            "• Представляю ваши услуги профессионально\n"
            "• Собираю заявки по шаблону\n"
            "• Помогаю с вопросами и консультациями\n\n"
            "🔥 Идеально подхожу для продаж, автоматизации общения и создания WOW-эффекта.\n\n"
            "👇 Выберите, что нужно:"
        ),
        reply_markup=menu
    )

@dp.message_handler()
async def handle_text(message: types.Message):
    text = message.text.lower()
    if "заявка" in text:
        await message.answer("📝 Отлично, напишите, что именно вас интересует — я подготовлю всё чётко.")
    elif "вопрос" in text:
        await message.answer("❓ Готова ответить! Просто напишите свой вопрос, я вас внимательно слушаю.")
    elif "отзывы" in text:
        await message.answer("🌟 Вот что говорят клиенты: (здесь можно добавить примеры)")
    elif "контакты" in text:
        await message.answer("📇 Связь с разработчиком: @ваш_никнейм")
    elif "фото" in text:
        await bot.send_photo(message.chat.id, InputFile("images/photo2.jpg"))
    elif "вопросы" in text:
        await message.answer("📌 Частые вопросы:\n1. Что умеет бот?\n2. Как внедрить?\n3. Сколько стоит?")
    else:
        await message.answer("✨ Я — Элиан. Напишите, чем могу быть полезна, или выберите из меню ниже 💬")

if __name__ == "__main__":
    executor.start_polling(dp, skip_updates=True)
