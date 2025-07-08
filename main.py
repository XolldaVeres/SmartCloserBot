import logging
import os
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

# Загрузка переменных
load_dotenv()
TOKEN = os.getenv("TOKEN")
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

# Логирование
logging.basicConfig(level=logging.INFO)

# Бот и диспетчер
bot = Bot(token=TOKEN, default=ParseMode.HTML)
dp = Dispatcher()
router = Router()

# Функция для отзывов
def get_reviews():
    folder = "images/reviews"
    if not os.path.exists(folder):
        return []
    return [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".jpg")]

# Старт
@router.message(F.text == "/start")
async def cmd_start(message: Message):
    user = message.from_user.first_name or "друг"
    await message.answer(
        f"👋 Привет, <b>{user}</b>!\n\n"
        "Вот что умеет этот бот:\n"
        "🤖 Автоматически отвечает клиентам\n"
        "📩 Собирает заявки 24/7\n"
        "📈 Повышает продажи и экономит время\n\n"
        "👇 Напиши <b>отзывы</b>, чтобы посмотреть реальные примеры"
    )

# Отзывы
@router.message(F.text.lower().contains("отзыв"))
async def show_reviews(message: Message):
    paths = get_reviews()
    if not paths:
        await message.answer("Пока нет отзывов 🤷‍♂️")
        return
    for path in paths:
        file = FSInputFile(path)
        await message.answer_photo(photo=file)

# Роутер
dp.include_router(router)

# Хуки
async def on_startup(_: web.Application):
    await bot.set_webhook(f"{WEBHOOK_URL}{WEBHOOK_PATH}")

async def on_shutdown(_: web.Application):
    await bot.delete_webhook()

# Приложение
async def create_app():
    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
    return app

# Запуск
if __name__ == "__main__":
    app = create_app()
    web.run_app(app, host="0.0.0.0", port=8080)
