import logging
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import FSInputFile, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode
import os
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

dp = Dispatcher()
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)

user_states = {}

main_buttons = [
    ("📝 Оставить заявку", "leave_request"),
    ("💡 Посмотреть функции", "features"),
    ("📞 Контакты", "contacts"),
    ("❤️ Отзывы", "reviews"),
    ("❓ Помощь", "help")
]

async def send_main_menu(message: Message):
    builder = InlineKeyboardBuilder()
    for text, data in main_buttons:
        builder.button(text=text, callback_data=data)
    builder.adjust(2)
    photo_path = FSInputFile("images/photo2.jpg")
    await message.answer_photo(
        photo=photo_path,
        caption=(
            "✨ <b>Здравствуйте, сэр!</b>\n\n"
            "Меня зовут <b>Элиан</b>, я ваш Telegram-ассистент 💌\n"
            "Я умею:\n"
            "• Отвечать клиентам 24/7\n"
            "• Принимать заявки и передавать их вам\n"
            "• Презентовать услуги или бизнес\n"
            "• Быстро встраиваться в вашу команду ❤️‍🔥\n\n"
            "Выберите, с чего хотите начать — или просто напишите мне 🥰"
        ),
        reply_markup=builder.as_markup()
    )

@dp.message(lambda message: message.text.lower() in ["/start", "привет", "старт"])
async def start(message: Message):
    await send_main_menu(message)

@dp.callback_query()
async def handle_callbacks(callback: types.CallbackQuery):
    data = callback.data
    await callback.answer()
    
    if data == "leave_request":
        user_states[callback.from_user.id] = {"step": "name", "answers": {}}
        await callback.message.answer("Как я могу к вам обращаться? 😊")
    elif data == "features":
        await callback.message.answer(
            "💼 Возможности бота:\n"
            "• Приём заявок и отправка в CRM\n"
            "• Ответы клиентам и фильтрация\n"
            "• Отправка прайсов, PDF, медиа\n"
            "• Сбор базы клиентов и аналитика 📊"
        )
    elif data == "contacts":
        await callback.message.answer("📬 Свяжитесь с нами: @yourusername или отправьте заявку!")
    elif data == "reviews":
        await callback.message.answer("⭐ Отзывы наших клиентов скоро появятся тут!")
    elif data == "help":
        await callback.message.answer("❓ Напишите мне, если что-то непонятно. Я рядом! 💖")

@dp.message()
async def handle_message(message: Message):
    user_id = message.from_user.id
    state = user_states.get(user_id)
    
    if state:
        step = state["step"]
        answers = state["answers"]

        if step == "name":
            answers["name"] = message.text
            state["step"] = "niche"
            await message.answer("Какой у вас бизнес или ниша? 🏢")
        elif step == "niche":
            answers["niche"] = message.text
            state["step"] = "bot_type"
            await message.answer("Какой бот вам нужен и для чего? (например, заявки, поддержка, база) 🤖")
        elif step == "bot_type":
            answers["bot_type"] = message.text
            state["step"] = "functions"
            await message.answer("Какие функции нужны? Пример: заявки, рассылка, автоответ, CRM 💼")
        elif step == "functions":
            answers["functions"] = message.text
            state["step"] = "contacts"
            await message.answer("Оставьте контакты для связи (Telegram, номер или сайт) 📱")
        elif step == "contacts":
            answers["contacts"] = message.text
            state["step"] = "media"
            await message.answer("Прикрепите фото, видео или файлы (по желанию), и я передам всё 💌")
        elif step == "media":
            answers["media"] = "Есть вложение" if message.photo or message.document else "Без вложений"
            await message.answer("Спасибо! Я передала всё в команду 💖 Мы скоро свяжемся!")
            print(f"Заявка от {user_id}:\n{answers}")
            user_states.pop(user_id)
    else:
        await message.answer('Если хочешь оставить заявку — нажми кнопку или напиши "заявка" 😊')

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
