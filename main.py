import logging
from aiogram import Bot, Dispatcher, types
from aiogram.utils.executor import start_webhook
import openai
import os

API_TOKEN = os.getenv("TOKEN")
WEBHOOK_HOST = os.getenv("WEBHOOK_URL")
WEBHOOK_PATH = f"/webhook"
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

WEBAPP_HOST = "0.0.0.0"
WEBAPP_PORT = int(os.getenv("PORT", 8000))

openai.api_key = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)

@dp.message_handler(commands=['start', 'help'])
async def send_welcome(message: types.Message):
    await message.reply("Привет! Я твой умный ассистент.")

@dp.message_handler()
async def chat_with_gpt(message: types.Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты вежливый Telegram-бот."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = response.choices[0].message.content
        await message.reply(reply)
    except Exception as e:
        await message.reply("Ошибка 😢")
        logging.exception(e)

async def on_startup(dp):
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(dp):
    await bot.delete_webhook()

from fastapi import FastAPI

app = FastAPI()

@app.on_event("startup")
async def startup():
    await on_startup(dp)

@app.on_event("shutdown")
async def shutdown():
    await on_shutdown(dp)

from aiogram import executor
from starlette.middleware.wsgi import WSGIMiddleware
from fastapi.middleware.cors import CORSMiddleware

# запустить dispatcher через webhook
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from starlette.responses import PlainTextResponse
from starlette.requests import Request

@app.post(WEBHOOK_PATH)
async def telegram_webhook(request: Request):
    body = await request.body()
    update = types.Update.de_json(body.decode('utf-8'))
    await dp.process_update(update)
    return PlainTextResponse("ok")
