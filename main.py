import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

BOT_TOKEN = "твой_токен_сюда"  # временно напрямую

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 Заказать бота", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="📞 Связаться", url="https://t.me/santafe2025_bot")],
        [InlineKeyboardButton(text="📂 Портфолио", url="https://kwork.ru/user/vasyaosipov02")],
        [InlineKeyboardButton(text="📊 Что умеет бот?", callback_data="features")],
        [InlineKeyboardButton(text="🎙 Голосовая консультация", callback_data="voice")]
    ])
    caption = (
        "<b>🔥 Telegram-боты под ключ</b>\n\n"
        "Автоматизация продаж, заявок, консультаций.\n"
        "ИИ, CRM, оплата, голос, рассылки.\n\n"
        "💰 От 5 000₽ до 300 000₽"
    )
    photo = InputFile(path="images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=caption, reply_markup=keyboard)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
