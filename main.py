import os
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()


@dp.message(F.text.lower().in_({"/start", "старт"}))
async def start(message: Message):
    user_name = message.from_user.first_name or "друг"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📸 Посмотреть отзывы и примеры", callback_data="show_reviews")]
    ])
    await message.answer(
        f"👋 Привет, {user_name}!\n\n"
        f"<b>Я — SmartCloserBot 🤖</b>\n\n"
        f"🚀 Помогаю продавать 24/7, даже когда ты спишь\n"
        f"💬 Отвечаю клиентам вместо тебя\n"
        f"🧠 Умею подводить к заявке и продажам\n"
        f"📊 Идеален для бизнеса, авто, услуг и не только\n\n"
        f"👇 Нажми, чтобы увидеть отзывы и примеры",
        reply_markup=kb
    )


@dp.callback_query(F.data == "show_reviews")
async def show_reviews(callback: types.CallbackQuery):
    media = types.MediaGroup(
        media=[
            types.InputMediaPhoto(media=types.FSInputFile("images/reviews/photo_2025-07-05_21-20-02.jpg")),
            types.InputMediaPhoto(media=types.FSInputFile("images/reviews/photo_2025-07-05_21-20-02 (2).jpg")),
            types.InputMediaPhoto(media=types.FSInputFile("images/reviews/photo_2025-07-05_21-20-03.jpg")),
            types.InputMediaPhoto(media=types.FSInputFile("images/reviews/photo_2025-07-05_23-16-11.jpg")),
            types.InputMediaPhoto(media=types.FSInputFile("images/reviews/photo_2025-07-08_16-18-22.jpg")),
        ]
    )
    await callback.message.answer_media_group(media)
    await callback.message.answer("⭐️ Вот примеры отзывов от довольных клиентов.\n\n"
                                  "Если хочешь такой же бот — пиши, и я всё настрою под тебя 😉")
    await callback.answer()


@dp.message()
async def fallback(message: Message):
    await message.answer("Напиши /start или нажми на кнопку, чтобы начать 🌟")


async def main():
    await bot.set_webhook(WEBHOOK_URL)
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    return app


if __name__ == "__main__":
    web.run_app(main(), port=int(os.getenv("PORT", 8080)))
