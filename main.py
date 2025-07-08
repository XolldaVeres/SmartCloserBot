import os
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InputMediaPhoto, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.webhook.aiohttp_server import setup_application
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
router = Router()


@router.message(F.text == "/start")
async def start_handler(message: types.Message):
    name = message.from_user.first_name or "друг"
    text = (
        f"👋 Привет, <b>{name}</b>!\n\n"
        "🤖 Это SmartCloserBot — Telegram-бот, который помогает продавать 24/7 💸\n\n"
        "✅ Автоматически отвечает клиентам\n"
        "✅ Ведёт по воронке и собирает заявки\n"
        "✅ Экономит время и продаёт без участия\n\n"
        "👇 Нажми кнопку, чтобы увидеть отзывы и примеры:"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📸 Посмотреть отзывы", callback_data="show_reviews")]
        ]
    )
    await message.answer_photo(
        photo=FSInputFile("images/presentation.jpg"),
        caption=text,
        reply_markup=keyboard
    )


@router.callback_query(F.data == "show_reviews")
async def show_reviews(callback_query: types.CallbackQuery):
    image_folder = "images/reviews"
    image_files = sorted([
        f for f in os.listdir(image_folder)
        if f.endswith((".jpg", ".jpeg", ".png"))
    ])

    media = []
    for i, image_name in enumerate(image_files):
        image_path = os.path.join(image_folder, image_name)
        if i == 0:
            media.append(InputMediaPhoto(media=FSInputFile(image_path), caption="Вот что говорят о работе бота 👇"))
        else:
            media.append(InputMediaPhoto(media=FSInputFile(image_path)))

    if media:
        await callback_query.message.answer_media_group(media)
    else:
        await callback_query.message.answer("Отзывов пока нет.")

    await callback_query.answer()


async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)


def create_app():
    dp.include_routers(router)
    app = web.Application()
    dp.startup.register(on_startup)
    setup_application(app, dp, bot=bot)
    return app


if __name__ == "__main__":
    import asyncio
    web.run_app(create_app(), host="0.0.0.0", port=8080)
