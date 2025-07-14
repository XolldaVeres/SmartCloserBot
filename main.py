import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
import openai

# Загрузка переменных окружения
load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

# Инициализация бота
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Хранилище данных пользователей
user_data = {}

# Промо-текст
PROMO_TEXT = (
    "<b>🔥 Этот бот — не просто чат-бот.</b>\n"
    "Он как умный ассистент, который умеет:<b> презентовать, вести диалог, фильтровать мусор</b> и делать всё красиво.\n"
    "Создан, чтобы <b>выделить вас среди конкурентов и собирать заявки</b> 24/7."
)

# Кнопки
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="💬 Что умеет бот?", callback_data="about")],
    [InlineKeyboardButton(text="📦 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="apply")],
    [InlineKeyboardButton(text="🤖 Просто пообщаться", callback_data="chat")]
])

# Стартовая команда
@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=photo,
            caption=f"{PROMO_TEXT}\n\n👇 Выбери, что тебе интересно:",
            reply_markup=keyboard
        )
    else:
        await message.answer(f"{PROMO_TEXT}\n\n👇 Выбери, что тебе интересно:", reply_markup=keyboard)

@dp.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    await callback.message.answer(
        "🤖 <b>Этот бот помогает:</b>\n"
        "• Привлекать клиентов\n"
        "• Отвечать на вопросы\n"
        "• Презентовать ваши услуги\n"
        "• Собрать заявку и передать вам\n\n"
        "<i>Создан, чтобы выделяться, вызывать доверие и продавать красиво.</i>"
    )

@dp.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "📦 <b>Что входит:</b>\n"
        "• ИИ-ассистент с диалогами\n"
        "• Кнопки, анкета и оформление\n"
        "• Адаптация под твой бизнес\n"
        "• Поддержка и доработки\n\n"
        "💰 <b>Цены:</b> от 10 000 до 100 000 ₽\n<i>Зависит от задач и функционала</i>"
    )

@dp.callback_query(F.data == "chat")
async def free_chat(callback: CallbackQuery):
    await callback.message.answer("Можешь просто написать мне, я постараюсь ответить 😊")

@dp.callback_query(F.data == "apply")
async def start_form(callback: CallbackQuery):
    user_data[callback.from_user.id] = {}
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Франшиза детского сада», «Приёмка квартир» и т.д.)")

# Фильтр неадеквата
def is_nonsense(text: str) -> bool:
    return len(text) > 20 and any(char.isdigit() for char in text) == False and len(set(text.lower())) < 7

# Обработка текста
@dp.message(F.text)
async def collect_info(message: Message):
    uid = message.from_user.id
    if uid not in user_data:
        if is_nonsense(message.text):
            await message.answer("Пожалуйста, напишите чуть понятнее 🙏")
            return

        # Обычный диалог
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты тёплый, вежливый и умный ассистент по боту-презентации, помогаешь разобраться и вызвать доверие."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = response.choices[0].message.content
        await message.answer(reply)
        return

    # Сбор информации
    data = user_data[uid]
    steps = ["activity", "goal", "important", "materials", "ai_help", "budget"]
    prompts = {
        "activity": "2️⃣ Что вы хотите от бота? (Собирать заявки, продавать, показать примеры)",
        "goal": "3️⃣ Что для вас главное? (Доверие, простота, автоматизация и т.д.)",
        "important": "4️⃣ Есть ли фото, видео или тексты? Напишите — «да» или «нет»",
        "materials": "5️⃣ Хочешь, чтобы ИИ помогал отвечать? Напишите — «да» или «нет»",
        "ai_help": "6️⃣ Укажите примерный бюджет или ожидания по затратам",
        "budget": None
    }
    for step in steps:
        if step not in data:
            if is_nonsense(message.text):
                await message.answer("Пожалуйста, напишите чуть понятнее 🙏")
                return
            data[step] = message.text
            next_step = prompts[step]
            if next_step:
                await message.answer(next_step)
            else:
                info = user_data.pop(uid)
                summary = (
                    f"📩 <b>Новая заявка от @{message.from_user.username or 'гость'}:</b>\n"
                    f"1. {info['activity']}\n2. {info['goal']}\n3. {info['important']}\n"
                    f"4. {info['materials']}\n5. {info['ai_help']}\n6. {info['budget']}"
                )
                await message.answer("Спасибо! Я передал заявку. Мы свяжемся с вами 📬")
                await bot.send_message(chat_id=OWNER_ID, text=summary)
            break

# Запуск
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
