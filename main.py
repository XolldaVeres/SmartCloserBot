import os
import logging
import json
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InputMediaPhoto, ReplyKeyboardRemove
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.types import BotCommand
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
client = OpenAI(api_key=OPENAI_API_KEY)

# Кнопки
menu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📋 Услуги", callback_data="services")],
    [InlineKeyboardButton(text="📍 Наш адрес", callback_data="address")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="request")],
    [InlineKeyboardButton(text="⭐ Отзывы", callback_data="feedback")],
    [InlineKeyboardButton(text="🤖 Бот-пример", url="https://t.me/SmartCloser15Bot")]
])

@dp.message(F.text == "/start")
async def start_handler(message: Message):
    photo = FSInputFile("images/photo2.jpg")
    await message.answer_photo(photo, caption="""
🚗 <b>Премиум детейлинг студия</b>

Химчистка, полировка, керамика и защита салона и кузова.
Работаем с любовью и качественно ✨

Готов(а) узнать больше или оставить заявку? 👇
""", reply_markup=menu)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer("📋 <b>Наши услуги:</b>\n— Полировка\n— Керамика\n— Химчистка\n— Защита ЛКП и др.")

@dp.callback_query(F.data == "address")
async def address_handler(callback: CallbackQuery):
    await callback.message.answer("📍 Мы находимся рядом с вами — здесь может быть ваш адрес 🙂")

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    folder = "images/reviews"
    media = []
    for file in os.listdir(folder):
        if file.endswith(".jpg") or file.endswith(".png"):
            media.append(InputMediaPhoto(media=FSInputFile(f"{folder}/{file}")))
    if media:
        await callback.message.answer_media_group(media)
    else:
        await callback.message.answer("Пока нет отзывов.")

# Заявка — простой шаблон
@dp.callback_query(F.data == "request")
async def request_handler(callback: CallbackQuery):
    await callback.message.answer("📝 Давайте оформим заявку.\n\nНапишите, пожалуйста:\n1. Имя (например: Алексей)")
    await dp.fsm.set_state(callback.from_user.id, "wait_name")

@dp.message(F.text, state="wait_name")
async def form_name(message: Message):
    name = message.text
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump({"name": name}, f)
    await message.answer("2. Что нужно сделать? (например: химчистка салона)")
    await dp.fsm.set_state(message.from_user.id, "wait_goal")

@dp.message(F.text, state="wait_goal")
async def form_goal(message: Message):
    goal = message.text
    await message.answer("3. Бюджет (примерно от ... ₽)")
    await dp.fsm.set_state(message.from_user.id, "wait_budget")

@dp.message(F.text, state="wait_budget")
async def form_budget(message: Message):
    budget = message.text
    await message.answer("4. Когда удобно? (например: завтра, выходные)")
    await dp.fsm.set_state(message.from_user.id, "wait_date")

@dp.message(F.text, state="wait_date")
async def form_date(message: Message):
    date = message.text
    await message.answer("5. Прикрепите фото авто (если есть) или напишите 'нет'")
    await dp.fsm.set_state(message.from_user.id, "wait_photo")

@dp.message(state="wait_photo")
async def form_photo(message: Message):
    file_info = None
    if message.photo:
        file_info = await bot.get_file(message.photo[-1].file_id)
        file_path = file_info.file_path
        await bot.download_file(file_path, f"images/request_photo.jpg")
    await message.answer("✅ Спасибо! Мы свяжемся с вами.")
    with open("memory.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    text = f"💬 Новая заявка:\n\n👤 Имя: {data['name']}\n🛠 Услуга: {message.text}\n📞 Telegram: @{message.from_user.username}"
    await bot.send_message(OWNER_ID, text)

# ИИ-ответы
@dp.message()
async def ai_reply(message: Message):
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": "Ты вежливый Telegram-ассистент детейлинг студии. Отвечай кратко и по делу."},
                      {"role": "user", "content": message.text}],
            temperature=0.7
        )
        reply = response.choices[0].message.content
        await message.answer(reply)
    except Exception:
        await message.answer("⚠️ Извините, произошла ошибка. Попробуйте позже.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
