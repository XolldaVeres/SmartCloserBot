import logging
import os
import re
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
ai = AsyncOpenAI(api_key=OPENAI_API_KEY)

user_data = {}
user_memory = {}

def is_garbage(text):
    return bool(re.fullmatch(r"[;,.\-_=+!?@#$%^&*()\[\]{}<>\\|/:\"'`~\d\s]{3,}", text.strip().lower())) or len(text.strip()) < 3

# КНОПКИ
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📌 Услуги и цены", callback_data="about")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="talk")],
    [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="apply")],
])

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=photo,
            caption=(
                f"<b>Привет! Я SmartCloser 🤖</b>\n\n"
                f"Я представляю услуги умных Telegram-ботов.\n"
                f"Могу рассказать, подсказать и даже развлечь 😊\n\n"
                f"Нажми кнопку ниже или просто напиши сообщение ✍️"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer(
            f"<b>Привет! Я SmartCloser 🤖</b>\n\n"
            f"Я представляю услуги умных Telegram-ботов.\n"
            f"Могу рассказать, подсказать и даже развлечь 😊\n\n"
            f"Нажми кнопку ниже или просто напиши сообщение ✍️",
            reply_markup=keyboard
        )

@dp.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    await callback.message.answer(
        "💼 <b>Что может такой бот?</b>\n\n"
        "— Умно отвечает и ведёт диалог 24/7\n"
        "— Собирает заявки и передаёт их тебе\n"
        "— Делает презентацию твоего бизнеса\n"
        "— Выглядит стильно и вызывает доверие\n"
        "— Говорит так, чтобы тебя хотели слушать и покупать 💬"
    )

@dp.callback_query(F.data == "talk")
async def just_chat(callback: CallbackQuery):
    await callback.message.answer("Напиши мне что-нибудь, и я постараюсь ответить 😊")

@dp.callback_query(F.data == "apply")
async def start_form(callback: CallbackQuery):
    user_data[callback.from_user.id] = {}
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Франшиза детского сада», «Приёмка квартир» и т.д.)")

@dp.message(F.text)
async def collect_info(message: Message):
    uid = message.from_user.id
    text = message.text.strip()

    if uid not in user_data:
        if is_garbage(text):
            return await message.answer("🤔 Можешь уточнить? Я пока не понял смысл…")

        memory = user_memory.get(uid, [])[-5:]
        memory.append({"role": "user", "content": text})

        chat_history = [{"role": "system", "content": "Ты тёплый, вежливый и полезный ассистент, который помогает, развлекает и ведёт клиента к заказу Telegram-бота или услуги. Отвечай кратко, умно и с душой."}]
        chat_history.extend(memory)

        response = await ai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=chat_history
        )

        reply = response.choices[0].message.content
        memory.append({"role": "assistant", "content": reply})
        user_memory[uid] = memory[-10:]  # храним последние 10 сообщений

        return await message.answer(reply)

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
            if is_garbage(text):
                return await message.answer("⚠️ Пожалуйста, напиши чуть подробнее. Это поможет лучше понять тебя!")

            data[step] = text
            next_prompt = prompts[step]
            if next_prompt:
                return await message.answer(next_prompt)
            else:
                summary = (
                    f"📩 <b>Новая заявка от @{message.from_user.username}:</b>\n"
                    f"1. {data['activity']}\n"
                    f"2. {data['goal']}\n"
                    f"3. {data['important']}\n"
                    f"4. {data['materials']}\n"
                    f"5. {data['ai_help']}\n"
                    f"6. {data['budget']}"
                )
                await message.answer("Спасибо! Я передал заявку. Мы свяжемся с вами 📬")
                await bot.send_message(chat_id=OWNER_ID, text=summary)
                user_data.pop(uid)
            break

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
