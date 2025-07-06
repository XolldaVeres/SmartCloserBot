import os
from aiogram import Bot, Dispatcher, types
from aiogram.dispatcher.webhook import TelegramUpdate
from aiogram.dispatcher.router import Router
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
import openai
import aiohttp.web

# ——— читаем из ENV ————————————————
BOT_TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")  # полный URL: https://<твое>.up.railway.app

if not BOT_TOKEN or not OPENAI_API_KEY or not WEBHOOK_URL:
    raise RuntimeError("❌ Токены или адрес web‑hook не заданы в ENV")

# ——— инициализация ————————————————
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
openai.api_key = OPENAI_API_KEY

# ——— команды ——————————————————————
@router.message(commands=["start"])
async def start_handler(message: types.Message):
    await message.answer("Привет! Я бот помощник с OpenAI и webhook 🎉")

@router.message()
async def echo_all(message: types.Message):
    # пример обращения к OpenAI
    resp = await openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": message.text}]
    )
    await message.answer(resp.choices[0].message.content)

dp.include_router(router)

# ——— настройки webhook ——————————————
async def on_startup(app: aiohttp.web.Application):
    await bot.set_webhook(WEBHOOK_URL)
    await bot.set_my_commands([BotCommand(command="start", description="Запустить бота")])

async def on_shutdown(app: aiohttp.web.Application):
    await bot.delete_webhook()
    await bot.session.close()

# ——— запускаем aiohttp ——————————————
def main():
    app = aiohttp.web.Application()
    setup_application(app, dp, SimpleRequestHandler())
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    port = int(os.getenv("PORT", "8080"))
    aiohttp.web.run_app(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
