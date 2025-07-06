import os
from aiohttp import web
from aiogram import Bot, Dispatcher, Router, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from openai import AsyncOpenAI, DefaultAioHttpClient

BOT_TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
router = Router()
dp.include_router(router)

openai = AsyncOpenAI(api_key=OPENAI_KEY, http_client=DefaultAioHttpClient())

# Хранилище премиум-статуса (просто словарь в памяти)
premium_users = set()

@router.message(commands=["start"])
async def cmd_start(msg: types.Message):
    photo = FSInputFile("images/presentation.jpg")
    await msg.answer_photo(photo, caption=(
        "<b>👋 Привет!</b>\n"
        "Я — продающий бот-презентация. Рассказываю, убеждаю, продаю.\n\n"
        "💡 Я понимаю текст и голос.\n"
        "🎤 Хочешь, чтобы я отвечал голосом? Напиши /premium\n"
    ))

@router.message(commands=["premium"])
async def enable_premium(msg: types.Message):
    premium_users.add(msg.from_user.id)
    await msg.answer("🔓 <b>Премиум включён!</b> Теперь я буду отвечать голосом.")

@router.message(commands=["premium_off"])
async def disable_premium(msg: types.Message):
    premium_users.discard(msg.from_user.id)
    await msg.answer("🔕 Премиум отключён. Отвечаю только текстом.")

@router.message(content_types=types.ContentType.VOICE)
async def voice_in(msg: types.Message):
    f = await bot.get_file(msg.voice.file_id)
    data = await bot.download_file(f.file_path)
    res = await openai.audio.transcriptions.create(model="whisper-1", file=data.read(), filename="voice.ogg")
    text = res.text
    await msg.answer(f"🎙 Ты сказал: <i>{text}</i>")
    await text_in(msg, text)

async def text_in(msg: types.Message, text=None):
    prompt = text or msg.text or ""
    resp = await openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role":"user","content":prompt}]
    )
    reply = resp.choices[0].message.content
    await msg.answer(reply)

    # Если пользователь в премиуме — отправляем TTS
    if msg.from_user.id in premium_users:
        speech = await openai.audio.speech.create(model="tts-1", voice="alloy", input=reply)
        voice_bytes = await speech.read()
        with open("/tmp/out.mp3", "wb") as f:
            f.write(voice_bytes)
        await msg.answer_voice(types.FSInputFile("/tmp/out.mp3"))
    else:
        await msg.answer("🔒 Хочешь голос? Напиши /premium")

@router.message()
async def fallback(msg: types.Message):
    await text_in(msg)

async def on_startup(app: web.Application):
    await bot.set_webhook(WEBHOOK_URL)

async def on_cleanup(app: web.Application):
    await bot.delete_webhook()
    await openai.aclose()

app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/")
setup_application(app, dp, bot=bot)

app.on_startup.append(on_startup)
app.on_cleanup.append(on_cleanup)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
