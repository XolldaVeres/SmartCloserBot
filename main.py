import logging
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
from aiogram.utils.markdown import hbold
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

@dp.message(F.text == "/start")
async def start_handler(message: types.Message):
    image_path = "images/presentation.jpg"
    if not os.path.exists(image_path):
        await message.answer("⚠️ Картинка презентации не найдена.")
        return

    image = FSInputFile(image_path)
    caption = (
        f"<b>Привет! 👋</b>\n\n"
        f"Позволь показать, как Telegram-бот может стать твоим незаменимым помощником в продажах: 🧠\n"
        f"{hbold('• Автоматически общается с клиентами 24/7 💬')}\n"
        f"{hbold('• Мгновенно отвечает на вопросы ⚡')}\n"
        f"{hbold('• Проводит клиента по воронке 📈')}\n"
        f"{hbold('• Собирает нужную инфу в реальном времени 📥')}\n\n"
        f"🍭 И это не просто бот. Это инструмент для роста. Напиши /help, чтобы узнать, на что он ещё способен!\n"
        f"🎁 А ещё получи <b>скидку 25%</b> за отзыв, приглашение друга или репост! 💌"
    )
    await message.answer_photo(image, caption)

@dp.message(F.text.lower().startswith("допустим") | F.text.lower().startswith("а если"))
async def sales_usecase(message: types.Message):
    reply = (
        f"Я могу помочь вам автоматизировать процессы продаж, предоставить аналитику по вашим клиентам, подсказать эффективные стратегии и многое другое.\n\n"
        f"Просто расскажи, в какой области вам нужна помощь, и я постараюсь предложить подходящее решение.\n"
        f"\n💡 <b>Пример:</b> Если ты продаёшь машины:\n"
        f"1. {hbold('Уведомления о новых заказах')} — бот оповестит о новых заявках.\n"
        f"2. {hbold('Ответы на частые вопросы')} — быстро закрывает возражения.\n"
        f"3. {hbold('Форма подбора')} — помогает выбрать авто по параметрам.\n"
        f"4. {hbold('Рекомендации по кредитам, страховке и тест-драйвам')} — доп. монетизация.\n"
        f"5. {hbold('Голосовые сообщения или видео')} — подаём как живой человек.\n\n"
        f"✨ Если клиент заинтересуется — бот сам предлагает платные функции.\n"
        f"🛠 И да, всё кастомизируем под твой бизнес."
    )
    await message.answer(reply)

async def on_startup(bot: Bot) -> None:
    await bot.set_webhook(WEBHOOK_URL)

async def on_shutdown(bot: Bot) -> None:
    await bot.delete_webhook()

async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    app = web.Application()
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    webhook_request_handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    webhook_request_handler.register(app, path="/")
    setup_application(app, dp, bot=bot)
    return app

if __name__ == "__main__":
    import asyncio
    from aiogram import web
    
    web.run_app(main())
