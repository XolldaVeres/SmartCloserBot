import os
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.types import FSInputFile
from openai import AsyncOpenAI, DefaultAioHttpClient

BOT_TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

openai_client = AsyncOpenAI(
    api_key=OPENAI_KEY,
    http_client=DefaultAioHttpClient()
)

@dp.message_handler(commands=["start"])
async def start_handler(message: types.Message):
    photo = FSInputFile("images/presentation.jpg")
    await message.answer_photo(photo, caption=(
        "👋 Привет! Я твой будущий продавец.\n\n"
        "Я сам провожу презентации, продаю, отвечаю на вопросы и умею становиться лучше с каждым днём.\n\n"
        "🚀 Хочешь увидеть, как я работаю?"
    ))

@dp.message_handler(content_types=types.ContentType.VOICE)
async def handle_voice(message: types.Message):
    voice = message.voice
    file = await bot.get_file(voice.file_id)
    file_path = file.file_path
    voice_data = await bot.download_file(file_path)

    audio_bytes = voice_data.read()
    transcription = await openai_client.audio.transcriptions.create(
        model="whisper-1",
        file=audio_bytes,
        filename="voice.ogg"
    )

    text = transcription.text
    await message.answer(f"🎧 Ты сказал: _{text}_", parse_mode="Markdown")
    await handle_text(message, text)

async def handle_text(message: types.Message, user_text=None):
    prompt = user_text if user_text else message.text

    response = await openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )
    reply = response.choices[0].message.content
    await message.answer(reply)

@dp.message_handler()
async def fallback(message: types.Message):
    await handle_text(message)

async def on_startup(app: web.Application):
    await bot.set_webhook(WEBHOOK_URL)

async def on_cleanup(app: web.Application):
    await bot.delete_webhook()
    await openai_client.aclose()

app = web.Application()
app.router.add_post("/", dp.webhook_handler())

app.on_startup.append(on_startup)
app.on_cleanup.append(on_cleanup)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
