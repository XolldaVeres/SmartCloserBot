import os
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import FSInputFile
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = os.getenv("TOKEN")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

@dp.message()
async def start_handler(message: types.Message):
    if message.text == "/start":
        photo = FSInputFile("images/presentation.jpg")
        await message.answer_photo(photo, caption="🚗 SmartCloserBot — авто продаёт сам. 24/7.\n\nЖми /help или пиши свой вопрос")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
