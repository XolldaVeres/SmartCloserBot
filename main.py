import logging, os
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import InputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

@dp.message(commands=["start"])
async def cmd_start(message: types.Message):
    # ... ваш код

@dp.callback_query()
async def handle_callback(call: types.CallbackQuery):
    # ... ваш код

async def on_startup():
    await bot.set_webhook(WEBHOOK_URL + "/webhook")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app = web.Application()
    dp.startup.register(on_startup)

    handler = SimpleRequestHandler(dispatcher=dp, bot=bot, webhook_path="/webhook")
    handler.register(app, path="/webhook")
    setup_application(app, dp, bot=bot)

    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
