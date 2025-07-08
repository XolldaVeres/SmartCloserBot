import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.client.default import DefaultBotProperties
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_PATH = "/webhook"

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    photo_path = "images/presentation.jpg"
    caption = (
        "👋 Привет! Это <b>демонстрационный Telegram-бот</b> 🤖\n\n"
        "Он может:\n"
        "• Представлять товар\n"
        "• Принимать заявки\n"
        "• Продавать за тебя 24/7\n\n"
        "👇 Посмотри сам, как это выглядит:"
    )

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="Попробовать бота", url="https://t.me/YourBotUsername")],
        [types.InlineKeyboardButton(text="Заказать такого же 🤖", url="https://t.me/YourManagerUsername")],
        [types.InlineKeyboardButton(text="Оставить заявку 📩", callback_data="leave_request")]
    ])

    await message.answer_photo(
        photo=types.FSInputFile(photo_path),
        caption=caption,
        reply_markup=keyboard
    )

@dp.callback_query(lambda c: c.data == "leave_request")
async def handle_request(callback_query: types.CallbackQuery):
    await callback_query.message.answer("📩 Оставь заявку: @YourManagerUsername")
    await callback_query.answer()

# Webhook-сервер
async def on_shutdown(app: web.Application):
    await bot.delete_webhook()

app = web.Application()
app.on_shutdown.append(on_shutdown)

SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
