import os
import logging
from aiogram import Bot, Dispatcher, Router, types
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import FSInputFile
from aiogram.utils.markdown import hbold
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.filters import CommandStart
from aiohttp import web
from openai import AsyncOpenAI

TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)
openai = AsyncOpenAI(api_key=OPENAI_KEY)

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    photo = FSInputFile("images/presentation.jpg")
    await message.answer_photo(photo, caption=f"{hbold('Привет! Я SmartCloser 🤖')}\n\nЯ покажу, как может выглядеть бот-продавец будущего — с интеллектом, стилем и голосом.\n\nНажми, чтобы узнать больше, или просто напиши свой вопрос 💬")

@router.message()
async def chat_with_ai(message: types.Message):
    try:
        response = await openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты презентационный Telegram-бот, который впечатляет клиента и продаёт сам себя."},
                {"role": "user", "content": message.text},
            ]
        )
        reply_text = response.choices[0].message.content.strip()
        await message.answer(reply_text)
    except Exception as e:
        logging.exception("OpenAI error:")
        await message.answer("Упс... что-то пошло не так. Попробуй ещё раз чуть позже 🙈")

async def on_startup(bot: Bot) -> None:
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(bot: Bot) -> None:
    await bot.delete_webhook()

async def main():
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
    setup_application(app, dp, on_startup=on_startup, on_shutdown=on_shutdown)
    return app

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    web.run_app(main(), host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
