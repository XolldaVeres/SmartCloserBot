import os
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import InputFile
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import CommandStart
from aiogram import F

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)  # Без ошибки, если переменная пуста

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

info_data = {}

start_text = """
👋 Привет! Я — бот-презентация. Помогу тебе собрать заявку на Telegram-бота.

Отвечай по шагам — и я всё сам оформлю.
Если не знаешь, что написать — я подскажу! 🧠
Напиши <b>готов</b>, чтобы начать.
"""

@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    await message.answer(start_text)

@dp.message(F.text.lower() == "готов")
async def ask_business(message: types.Message):
    info_data[message.from_user.id] = {}
    await message.answer("1️⃣ Напиши, чем ты занимаешься или что за проект? (Можно с сайтом)")

@dp.message(lambda msg: msg.from_user.id in info_data and "business" not in info_data[msg.from_user.id])
async def ask_goal(message: types.Message):
    info_data[message.from_user.id]["business"] = message.text
    await message.answer("2️⃣ Какая цель бота? Например: продавать, собирать заявки, отвечать за меня, презентовать...")

@dp.message(lambda msg: msg.from_user.id in info_data and "goal" not in info_data[msg.from_user.id])
async def ask_details(message: types.Message):
    info_data[message.from_user.id]["goal"] = message.text
    await message.answer("3️⃣ Что важно учесть: расписание, контакты, стиль общения, примеры?")

@dp.message(lambda msg: msg.from_user.id in info_data and "details" not in info_data[msg.from_user.id])
async def ask_media(message: types.Message):
    info_data[message.from_user.id]["details"] = message.text
    await message.answer("4️⃣ Хочешь прикрепить фото или видео? Просто пришли их сюда.")

@dp.message(F.photo | F.video)
async def collect_media(message: types.Message):
    info_data[message.from_user.id].setdefault("media", []).append(message)
    await message.answer("Добавил! Можешь ещё или напиши <b>готово</b>.")

@dp.message(F.text.lower() == "готово")
async def finish_and_send(message: types.Message):
    data = info_data.get(message.from_user.id, {})
    if not data:
        await message.answer("Ты ещё не начинал. Напиши <b>готов</b>.")
        return

    result = f"<b>Новая заявка от @{message.from_user.username}:</b>\n\n"
    result += f"📌 Проект: {data.get('business', '-') }\n"
    result += f"🎯 Цель: {data.get('goal', '-') }\n"
    result += f"📝 Детали: {data.get('details', '-') }\n"

    await bot.send_message(chat_id=OWNER_ID, text=result)

    media = data.get("media")
    if media:
        album = []
        for item in media:
            if item.photo:
                album.append(types.InputMediaPhoto(media=item.photo[-1].file_id))
            elif item.video:
                album.append(types.InputMediaVideo(media=item.video.file_id))
        if album:
            await bot.send_media_group(chat_id=OWNER_ID, media=album)

    await message.answer("Спасибо! Я всё передал. 🧠")
    info_data.pop(message.from_user.id, None)


if __name__ == '__main__':
    async def main():
        await dp.start_polling(bot)

    asyncio.run(main())
