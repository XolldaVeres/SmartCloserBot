import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import F
from aiogram.filters import CommandStart
from aiogram import Router
from aiogram.types import Message, CallbackQuery
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


dp = Dispatcher(storage=MemoryStorage())
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
router = Router()
dp.include_router(router)

keyboard = InlineKeyboardBuilder()
keyboard.button(text="📌 Частые вопросы", callback_data="faq")
keyboard.button(text="📬 Оставить заявку", callback_data="submit")
keyboard.button(text="❓ Задать вопрос", callback_data="question")
keyboard.button(text="📝 Отзывы", callback_data="reviews")
keyboard.button(text="🖼 Фото", callback_data="photos")
keyboard.button(text="📞 Контакты", callback_data="contacts")
keyboard.adjust(2)

@router.message(CommandStart())
async def start_handler(message: Message):
    user_first_name = message.from_user.first_name
    photo_path = "images/photo2.jpg"
    photo = FSInputFile(photo_path)
    text = (
        f"<b>Приветствую вас, {user_first_name} 🌹</b>\n\n"
        "Я — <i>Элиан</i>, Telegram-ассистент нового поколения:\n"
        "• Отвечаю на вас 24/7 🕰\n"
        "• Представляю ваши услуги <b>красиво и уверенно</b> 😌\n"
        "• Собираю заявки по шаблону 📝\n"
        "• Веду диалог как профессионал 💼\n\n"
        "🔥 Подхожу для продаж, консультаций и автоматизации общения."
    )
    await message.answer_photo(photo, caption=text, reply_markup=keyboard.as_markup())

@router.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    await callback.message.answer("Задаваемые вопросы пока не загружены 🌙")

@router.callback_query(F.data == "submit")
async def submit_handler(callback: CallbackQuery):
    await callback.message.answer("📬 Пожалуйста, опишите вашу задачу или услугу. Я всё передам, сэр.")

@router.callback_query(F.data == "question")
async def question_handler(callback: CallbackQuery):
    await callback.message.answer("❓ Напишите ваш вопрос — я с удовольствием отвечу.")

@router.callback_query(F.data == "reviews")
async def reviews_handler(callback: CallbackQuery):
    await callback.message.answer("📝 Отзывы пока на модерации. Но поверьте, они горячие 💬")

@router.callback_query(F.data == "photos")
async def photos_handler(callback: CallbackQuery):
    await callback.message.answer("📷 Визуальная часть скоро появится. Элиан ещё примеряет лучшие образы 💄")

@router.callback_query(F.data == "contacts")
async def contacts_handler(callback: CallbackQuery):
    await callback.message.answer("📞 Напишите <b>сюда</b>, и мы свяжемся с вами в ближайшее время.")

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
