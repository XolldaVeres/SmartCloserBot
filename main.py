import os
import logging
import re
import openai
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, InputFile
from aiogram.filters import CommandStart

BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = os.getenv("OWNER_ID")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

openai.api_key = OPENAI_API_KEY

def is_gibberish(text: str) -> bool:
    text = text.strip().lower()
    if not re.search(r'[а-яa-z]', text):
        return True
    if len(text) < 2:
        return True
    if re.fullmatch(r'[^\w\s]+', text):
        return True
    bad_samples = ["цук", "йцук", "sdf", "dfg", "ааа", "ффф", "test", "тест", "123", "dfgh", "ывы", "ава", "qwe"]
    return text in bad_samples

async def generate_reply(user_id: int, user_message: str) -> str:
    try:
        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты умный, тёплый Telegram-бот, который помогает продавать, консультирует, развлекает и вдохновляет. Отвечай понятно и по-дружески."},
                {"role": "user", "content": user_message}
            ],
            temperature=0.6,
            max_tokens=500,
        )
        return completion.choices[0].message["content"].strip()
    except Exception as e:
        logging.exception(e)
        return "⚠️ Ошибка при получении ответа. Попробуйте позже."

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Услуги и цены", callback_data="show_prices")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="show_usage")],
        [InlineKeyboardButton(text="🗣 Просто пообщаться", callback_data="just_chat")],
        [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="✉️ Написать разработчику", url="https://t.me/CVmorion")]
    ])

@dp.message(CommandStart())
async def cmd_start(message: Message):
    caption = (
        "Привет! Я <b>SmartCloser</b> 🤖\n\n"
        "Я представляю умнейших Telegram-ботов, которые:\n"
        "• Продают и отвечают 24/7 🧲\n"
        "• Помогают пользователям и развлекают 🌟\n"
        "• Автоматизируют заявки и общение 🌀\n"
        "• Сами объясняют зачем они нужны — ведь я такой 😎\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>"
    )
    photo = InputFile("images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=caption, reply_markup=get_main_keyboard())

@dp.callback_query(F.data == "show_prices")
async def show_prices(callback_query: CallbackQuery):
    text = (
        "<b>Цены и услуги:</b>\n"
        "• Бот-презентация — от <b>5 000 ₽</b>\n"
        "• Бот с AI-ассистентом — от <b>10 000 ₽</b>\n"
        "• Умный бот с рассылкой/заявками — от <b>15 000 ₽</b>\n"
        "• Индивидуальные решения — от <b>30 000 ₽</b>\n\n"
        "💡 Всё обсуждаемо. Спросите — подскажу!"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "show_usage")
async def show_usage(callback_query: CallbackQuery):
    text = (
        "<b>Где применяются:</b>\n"
        "• Продажи и заявки 24/7\n"
        "• Презентации товаров и услуг\n"
        "• Онлайн-консультации\n"
        "• Автоворонки и обучение\n"
        "• Поддержка клиентов\n"
        "• Онлайн-школы, маркетинг, чат-боты"
    )
    await callback_query.message.answer(text)

@dp.callback_query(F.data == "just_chat")
async def just_chat(callback_query: CallbackQuery):
    await callback_query.message.answer("🗨 Напиши любой вопрос или фразу, и я постараюсь ответить по делу и дружелюбно!")

@dp.callback_query(F.data == "leave_request")
async def leave_request(callback_query: CallbackQuery):
    await callback_query.message.answer("✍️ Напиши, что хочешь от бота — я передам всё разработчику!")

@dp.message()
async def handle_message(message: Message):
    if is_gibberish(message.text):
        await message.answer("🤔 Пожалуйста, переформулируй или уточни вопрос.")
        return

    await message.answer("⌛ Думаю над ответом...")
    reply = await generate_reply(message.from_user.id, message.text)
    await message.answer(reply)

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
