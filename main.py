import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

# Поддержка обеих переменных, автоматически
TOKEN = os.getenv("TG_TOKEN") or os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = dp

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer("👋 Привет! Это стабильный бот-презентация. Готов к расширению!")

async def on_startup(bot: Bot):
    await bot.set_webhook(WEBHOOK_URL)

def create_app():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
    app.on_startup.append(lambda _: on_startup(bot))
    return app

app = create_app()
