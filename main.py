import asyncio
import os
import openai
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiogram.types import (
    Message, FSInputFile, InputMediaPhoto, InputMediaVideo,
    InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
)

TOKEN = os.getenv("TOKEN")
openai.api_key = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

PRICE = "1 690 000 ₽"
MILEAGE = "164 000 км"
LOCATION = "Москва, м. Тёплый Стан, ул. Тёплый Стан 1"
PHONE1 = "8 (977) 908‑79‑77"
PHONE2 = "8 (999) 080‑45‑97"
AVITO_LINK = "https://www.avito.ru/moskva/avtomobili/hyundai_santa_fe_2.2_at_2015_164000km_7429762384"

SHORT_TEXT = (
    "🔥 <b>Hyundai Santa Fe 2.2 AT</b> | СРОЧНО до ПЯТНИЦЫ | ИДЕАЛ | ТОРГ ⚡️\n\n"
    "🚗 <b>2015 г., дизель 2.2, автомат, 4WD</b>\n"
    f"🛣 <b>Пробег:</b> {MILEAGE}\n"
    f"📍 <b>Где:</b> {LOCATION}\n"
    f"💰 <b>Цена:</b> {PRICE}\n"
    "📸 Фото: /photo   🎥 Видео: /video\n"
    f"🔗 <a href='{AVITO_LINK}'>Смотреть на Avito</a>\n"
    f"📞 Контакты:\n• {PHONE1}\n• {PHONE2}"
)

FULL_TEXT = (
    "1️⃣ Состояние:\n"
    "🔧 Обслужена, без ДТП, ПТС оригинал, <b>1 владелец</b>\n"
    "🧽 Чистый салон и кузов, всё работает\n\n"
    "2️⃣ Осмотр:\n"
    "📹 Видео по запросу\n"
    "🕓 Осмотр в любое время\n"
    "📍 У метро, удобная парковка\n\n"
    "3️⃣ Причина:\n"
    "🏗 Нужны средства на стройку — скидка до пятницы\n"
)

faq = {
    "1": "Автомобиль в наличии ✅",
    "2": f"Пробег: {MILEAGE}",
    "3": f"Цена: {PRICE}",
    "4": "ДТП: не было, чистая история",
    "5": "1 владелец, ПТС оригинал",
    "6": f"Осмотр возможен в любое время у м. Тёплый Стан",
    "contacts": f"📞 Контакты:\n• {PHONE1}\n• {PHONE2}"
}

keywords = {
    "наличие": "1",
    "есть": "1",
    "пробег": "2",
    "километраж": "2",
    "цена": "3",
    "стоимость": "3",
    "дтп": "4",
    "авария": "4",
    "владелец": "5",
    "птс": "5",
    "осмотр": "6",
    "где": "6",
    "смотреть": "6",
    "контакт": "contacts",
    "номер": "contacts",
    "телефон": "contacts"
}

def get_inline_faq():
    buttons = [
        [InlineKeyboardButton(text="1️⃣ Наличие", callback_data="1"),
         InlineKeyboardButton(text="2️⃣ Пробег", callback_data="2")],
        [InlineKeyboardButton(text="3️⃣ Цена", callback_data="3"),
         InlineKeyboardButton(text="4️⃣ ДТП", callback_data="4")],
        [InlineKeyboardButton(text="5️⃣ Владельцы", callback_data="5"),
         InlineKeyboardButton(text="6️⃣ Осмотр", callback_data="6")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@dp.message(Command("start"))
async def start_handler(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await message.answer_photo(photo, caption=SHORT_TEXT)
    else:
        await message.answer(SHORT_TEXT)
    await message.answer(FULL_TEXT)
    await message.answer("👇 Выберите вопрос или введите цифру, чтобы получить быстрый ответ:", reply_markup=get_inline_faq())

@dp.message(Command("photo"))
async def photo_handler(message: Message):
    media = []
    for i in range(1, 20):
        path = f"images/photo{i}.jpg"
        if os.path.exists(path):
            media.append(InputMediaPhoto(media=FSInputFile(path)))
    if not media:
        await message.answer("❌ Фото не найдены.")
        return
    chunks = [media[i:i + 10] for i in range(0, len(media), 10)]
    for group in chunks:
        await message.answer_media_group(group)

@dp.message(Command("video"))
async def video_handler(message: Message):
    path = "images/video1.mp4"
    if not os.path.exists(path):
        await message.answer("🎥 Видео пока не загружено.")
        return
    try:
        video = FSInputFile(path)
        await message.answer_video(video)
    except Exception:
        await message.answer("❌ Ошибка при отправке видео.")

@dp.message(Command("ask"))
async def ai_answer(message: Message):
    question = message.text.replace("/ask", "").strip()
    if not question:
        await message.answer("❓ Напишите вопрос после команды. Пример:\n/ask сколько владелец?")
        return

    system_prompt = (
        f"Ты помощник по продаже автомобиля Hyundai Santa Fe 2015.\n"
        f"Вот данные авто:\n"
        f"- Пробег: {MILEAGE}\n"
        f"- Цена: {PRICE}\n"
        f"- Местоположение: {LOCATION}\n"
        f"- Владельцы: 1\n"
        f"- Состояние: Без ДТП, ПТС оригинал\n"
        f"- Контакты: {PHONE1}, {PHONE2}\n\n"
        f"Отвечай как менеджер, дружелюбно, кратко, по делу. Если вопрос не по теме, отвечай вежливо, что бот отвечает только по авто."
    )

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0.5,
            max_tokens=150
        )
        answer = response.choices[0].message.content.strip()
        await message.answer(answer)
    except Exception:
        await message.answer("❌ Ошибка при обращении к нейросети.")

@dp.callback_query()
async def callback_query_handler(callback: CallbackQuery):
    answer = faq.get(callback.data)
    if answer:
        await callback.message.answer(answer)
    await callback.answer()

@dp.message()
async def catch_question(message: Message):
    txt = message.text.lower().strip()
    if txt in faq:
        await message.answer(faq[txt])
        return
    for word, code in keywords.items():
        if word in txt:
            await message.answer(faq[code])
            return

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
