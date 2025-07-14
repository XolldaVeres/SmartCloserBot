import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import OpenAI
import re
import os

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", "123456789"))

def get_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
        [InlineKeyboardButton(text="📍 Где применяется", callback_data="usecases")],
        [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="request")]
    ])

def is_garbage(text):
    if len(text) < 3:
        return True
    if re.fullmatch(r"[\W\d_]+", text):
        return True
    if re.fullmatch(r"[a-zA-Zа-яА-Я]{1,2}", text):
        return True
    return False

openai = OpenAI(api_key=OPENAI_API_KEY)

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

user_memory = {}

@dp.message(F.text == "/start")
async def start(message: Message):
    await message.answer(
        "<b>Привет! Я SmartCloser 🤖</b>\n\n"
        "Я представляю умнейших Telegram-ботов.\n"
        "Могу рассказать, подсказать и даже развлечь 😉\n\n"
        "<i>Нажми кнопку или напиши сообщение — я отвечу ✍️</i>",
        reply_markup=get_keyboard()
    )

@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    data = call.data
    if data == "services":
        await call.message.answer("💼 <b>Услуги и цены</b>\n\n"
                                  "• Бот-презентация: от 5 000 ₽\n"
                                  "• Бот с ИИ-ответами: от 15 000 ₽\n"
                                  "• Умный ассистент под ключ: от 50 000 ₽\n"
                                  "• Premium AI + CRM: от 150 000 ₽")
    elif data == "usecases":
        await call.message.answer("📍 <b>Где применяются</b>\n\n"
                                  "• Продажи и заявки 24/7\n"
                                  "• Презентация бизнеса\n"
                                  "• Обратная связь и поддержка\n"
                                  "• Telegram как сайт")
    elif data == "chat":
        await call.message.answer("💬 Напиши мне что угодно, я с радостью пообщаюсь и помогу!")
    elif data == "request":
        await call.message.answer("📥 Напиши, что ты хочешь от бота, и я передам это разработчику")
    await call.answer()

@dp.message()
async def ai_reply(message: Message):
    if is_garbage(message.text):
        return

    user_id = message.from_user.id
    prev_dialogue = user_memory.get(user_id, [])[-3:]

    prompt = [
        {"role": "system", "content": "Ты вежливый и дружелюбный ассистент, который помогает человеку понять, зачем ему Telegram-бот."},
    ] + prev_dialogue + [
        {"role": "user", "content": message.text}
    ]

    try:
        completion = openai.chat.completions.create(
            model="gpt-4",
            messages=prompt,
            temperature=0.7
        )
        reply = completion.choices[0].message.content
    except Exception as e:
        logging.error(f"OpenAI error: {e}")
        reply = "Что-то пошло не так, попробуй ещё раз."

    await message.reply(reply)

    history = user_memory.get(user_id, [])
    history.append({"role": "user", "content": message.text})
    history.append({"role": "assistant", "content": reply})
    user_memory[user_id] = history[-6:]

if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)
    asyncio.run(dp.start_polling(bot))
