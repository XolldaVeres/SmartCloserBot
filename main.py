import os
import json
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, FSInputFile, CallbackQuery, InputMediaPhoto,
    InlineKeyboardButton, InlineKeyboardMarkup
)
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

if not os.path.exists("memory.json"):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    with open("memory.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

faq_data = {
    "1": "Что ты умеешь как Telegram-бот?",
    "2": "Как ты собираешь заявки от клиентов?",
    "3": "Как Telegram-бот помогает бизнесу?",
    "4": "Чем ты полезнее обычного сайта?",
    "5": "Сколько стоит бот и от чего зависит цена?",
    "6": "Можно ли продать такого бота дороже?",
    "7": "Как выделиться с помощью Telegram-бота?",
    "8": "Есть примеры готовых решений?"
}

start_keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оставить заявку", callback_data="form")],
    [InlineKeyboardButton(text="\ud83d\udccc Частые вопросы", callback_data="faq")],
    [InlineKeyboardButton(text="\ud83d\uddfe Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="\ud83d\udd8a Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="\ud83d\udcb0 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="\ud83d\udccd Где применяется", callback_data="use_cases")]
])

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    await message.answer_photo(photo, caption=(
        "Добро пожаловать, босс \ud83d\ude0e\n\n"
        "Я Элиан \u2014 Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать\n\n"
        "Я умею:\n"
        "\u2014 вести диалог с интересом и уважением \ud83e\udde0\n"
        "\u2014 отвечать на любые вопросы клиента \ud83d\udcac\n"
        "\u2014 собирать заявку по шаблону \ud83d\udccb\n"
        "\u2014 работать без выходных и пауз \u23f0\n"
        "\u2014 выглядеть как элитный продукт \ud83e\uddec\n"
        "\u2014 усиливать доверие к вам и вашим услугам \ud83c\udf1f\n"
        "\u2014 и просто приятно удивлять \ud83d\ude0c\n\n"
        "Чтобы начать \u2014 нажмите кнопку ниже. Я вас жду \ud83c\udf37"
    ), reply_markup=start_keyboard)

@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    text = "Часто задаваемые вопросы:\n\n"
    for key, question in faq_data.items():
        text += f"{key}. {question}\n"
    text += "\nНапишите цифру или сам вопрос. Отвечу честно и по делу."
    await callback.message.answer(text)

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)]
    media = [InputMediaPhoto(media=photo) for photo in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer("\ud83d\udcbc Услуги и цены:\n\n\u2014 Telegram-бот ассистент: от 10 000 ₽\n\u2014 Индивидуальные функции: от 3 000 ₽\n\u2014 Под ключ: от 50 000 ₽ в зависимости от задач\n\u2014 Поддержка: от 2 000 ₽ в месяц")

@dp.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer("\ud83d\udccd Где применяется:\n\u2014 Продажи\n\u2014 Консультации\n\u2014 Запись на услуги\n\u2014 Презентация бизнеса\n\u2014 Автоматизация заявок")

@dp.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "name"}
    save_memory(memory)
    await callback.message.answer("Как к вам обращаться? (Например: Алексей)")

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "chat"}
    save_memory(memory)
    await callback.message.answer("Можем просто пообщаться. Спрашивайте что угодно \ud83d\ude0a")

@dp.message()
async def ai_handler(message: Message):
    user_id = str(message.from_user.id)
    memory = load_memory()
    session = memory.get(user_id, {})
    text = message.text.strip()

    if not text or set(text.lower()) <= set("йцукенгшщзхъэждлорпавыфячсмитьбю "):
        await message.answer("Не совсем понял, босс. Попробуйте иначе \ud83d\ude05")
        return

    # FAQ по цифрам и текстам
    for key, question in faq_data.items():
        if text == key or text.lower() in question.lower():
            response = await openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "Ты Telegram-ассистентка по имени Элиан. Отвечай на FAQ кратко, тепло и с пользой."},
                    {"role": "user", "content": question}
                ],
                temperature=0.6
            )
            await message.answer(response.choices[0].message.content)
            return

    # Режим заявки (не прерывать)
    if session.get("stage") == "name":
        session["name"] = text
        session["stage"] = "goal"
        await message.answer("Что вы хотите создать? (например: Telegram-бот для записи в салон)")
    elif session.get("stage") == "goal":
        session["goal"] = text
        session["stage"] = "price"
        await message.answer("Есть бюджет или ориентир? (Например: до 30 000 ₽)")
    elif session.get("stage") == "price":
        session["price"] = text
        session["stage"] = "media"
        await message.answer("Есть фото/видео/ссылка на ваш проект? (Можно прислать ссылку или описание)")
    elif session.get("stage") == "media":
        session["media"] = text
        session["stage"] = "done"
        memory[user_id] = session
        save_memory(memory)
        text = (
            f"<b>Новая заявка от {session.get('name')}</b>\n\n"
            f"<b>Цель:</b> {session.get('goal')}\n"
            f"<b>Бюджет:</b> {session.get('price')}\n"
            f"<b>Материалы:</b> {session.get('media')}\n"
            f"<b>Telegram:</b> @{message.from_user.username or '—'}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text)
        await message.answer("Спасибо, босс! Ваша заявка отправлена, скоро свяжемся \ud83d\udc51")
    else:
        # Обычное свободное общение
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": "Ты умная и обаятельная Telegram-ассистентка Элиан. Отвечай с теплом, логикой, примерами. Стиль: ассистент за 150к. Не будь шаблонной, но уважай пользователя."},
            {"role": "user", "content": text}
        ]
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            temperature=0.75
        )
        await message.answer(response.choices[0].message.content)
    memory[user_id] = session
    save_memory(memory)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
