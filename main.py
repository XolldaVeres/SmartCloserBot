import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# Кнопки
menu_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📌 Частые вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="ask")],
    [InlineKeyboardButton(text="⭐️ Отзывы", callback_data="reviews")],
    [InlineKeyboardButton(text="📸 Фото", callback_data="photos")],
    [InlineKeyboardButton(text="📬 Контакты", callback_data="contacts")],
    [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="request")]
])

# Старт
@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await message.answer_photo(
            photo,
            caption=(
                "👋 <b>Добро пожаловать, сэр!</b>\n\n"
                "Я — <b>Элиан</b>, интеллектуальный Telegram-ассистент 🤖\n"
                "Помогаю вам собирать заявки, вести диалог с клиентами и продавать как профи 💼✨\n\n"
                "📌 Выберите, что вас интересует — или сразу нажмите <b>«Оставить заявку»</b> 👇"
            ),
            reply_markup=menu_kb
        )
    else:
        await message.answer(
            "👋 Добро пожаловать, сэр!\n\n"
            "Я — Элиан, ваш Telegram-ассистент 🤖\n"
            "Выберите, что вас интересует, или оставьте заявку 👇",
            reply_markup=menu_kb
        )

# Ответы на кнопки
@dp.callback_query(F.data == "faq")
async def faq_handler(call: CallbackQuery):
    await call.message.answer(
        "📌 Частые вопросы:\n"
        "— Сколько стоит бот?\n"
        "— Какие бывают типы ботов?\n"
        "— Сколько времени занимает запуск?\n"
        "— Могу ли я сам что-то редактировать?\n"
        "— Есть ли поддержка?\n\n"
        "Задайте ваш вопрос — я отвечу ✨"
    )

@dp.callback_query(F.data == "ask")
async def ask_handler(call: CallbackQuery):
    await call.message.answer("✉️ Просто напишите свой вопрос — я с радостью отвечу вам!")

@dp.callback_query(F.data == "reviews")
async def reviews_handler(call: CallbackQuery):
    await call.message.answer("⭐️ Отзывы скоро появятся. Пока можете написать и задать любой вопрос!")

@dp.callback_query(F.data == "photos")
async def photos_handler(call: CallbackQuery):
    await call.message.answer("📸 Фото и видео примеры подключаются индивидуально. Уточните, если хотите увидеть!")

@dp.callback_query(F.data == "contacts")
async def contacts_handler(call: CallbackQuery):
    await call.message.answer("📬 Связаться: @CVmorion")

@dp.callback_query(F.data == "request")
async def request_handler(call: CallbackQuery):
    await call.message.answer(
        "📥 Оставим заявку? Просто отправьте сообщение в следующем формате:\n\n"
        "1. <b>Ваше имя</b> (например: Алексей)\n"
        "2. <b>Какой бот вам нужен</b> (рассылка, презентация, ИИ-ассистент и т.д.)\n"
        "3. <b>Под какой бизнес или задачу</b> (например: для автоуслуг, садика, франшизы...)\n"
        "4. <b>Какие функции нужны</b> (видео, голос, заявки, чат и т.д.)\n"
        "5. <b>Бюджет / срок</b> (если есть понимание)\n"
        "6. <b>Фото / видео / сайт / описание</b> — по желанию\n"
        "7. <b>Как с вами связаться</b> (Telegram, почта, телефон)\n\n"
        "✍️ Напишите всё в одном сообщении — и я сразу передам это разработчику."
    )

# ИИ-ответы
client = OpenAI(api_key=OPENAI_API_KEY)

@dp.message()
async def handle_ai(message: Message):
    if message.from_user.id != OWNER_ID:
        prompt = (
            f"Ты — Элиан, деловой, но тёплый Telegram-ассистент. "
            f"Пиши уважительно и по делу. Клиент задал: «{message.text}». "
            f"Ответь с пользой, вежливо, добавь чуть креатива, но без воды. Без 'здравствуйте'."
        )
        try:
            completion = client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "Ты помогаешь вести бизнес-диалог с клиентами."},
                    {"role": "user", "content": prompt}
                ]
            )
            await message.answer(completion.choices[0].message.content.strip())
        except Exception as e:
            logging.error(e)
            await message.answer("❗️ Временная ошибка, попробуйте ещё раз.")
    else:
        await message.answer("🔧 Я работаю, сэр. Все команды функционируют.")

# Запуск
if __name__ == "__main__":
    import asyncio
    from aiogram import executor
    from aiogram.utils.executor import start_polling

    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
