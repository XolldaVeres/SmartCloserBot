import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import InputFile, Message
from aiogram.utils import executor
from aiogram.dispatcher.filters import CommandStart
from aiogram.dispatcher import FSMContext
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher.filters.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = os.getenv("OWNER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN)
dp = Dispatcher(bot, storage=MemoryStorage())

class RequestForm(StatesGroup):
    business = State()
    bot_type = State()
    functions = State()
    contact = State()
    media = State()

@dp.message_handler(CommandStart())
async def start(message: Message):
    name = message.from_user.first_name
    photo = InputFile("images/photo2.jpg")
    caption = (
        f"<b>Приветствую, {name}!</b> 🌺\n\n"
        f"Я — <b>Элиан</b>, ваш персональный Telegram-ассистент.\n"
        f"Я помогаю автоматизировать заявки, отвечать на вопросы, продавать без выходных.\n\n"
        f"<b>Чем могу быть полезна?</b> 😊\n"
        f"— Сбор заявок\n— Поддержка 24/7\n— Красивое оформление\n— Речь от девушки 🤖❤️\n\n"
        f"Нажмите /request чтобы оставить заявку 💬\nИли просто напишите мне что-нибудь."
    )
    await bot.send_photo(message.chat.id, photo, caption=caption, parse_mode="HTML")

@dp.message_handler(commands=["request"])
async def request_start(message: Message):
    await message.answer("💡 Давайте создадим идеального бота для вас.\n\n<b>Какой у вас бизнес или проект?</b> (например: онлайн-школа, маркетинг, консультации)", parse_mode="HTML")
    await RequestForm.business.set()

@dp.message_handler(state=RequestForm.business)
async def set_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await message.answer("✨ <b>Какой бот вам нужен?</b> (например: заявочник, FAQ-бот, ассистент для чатов)", parse_mode="HTML")
    await RequestForm.bot_type.set()

@dp.message_handler(state=RequestForm.bot_type)
async def set_bot_type(message: Message, state: FSMContext):
    await state.update_data(bot_type=message.text)
    await message.answer("🔧 <b>Какие функции нужны?</b> (подсказка: приём заявок, интеграция с CRM, аналитика, база знаний и т.п.)", parse_mode="HTML")
    await RequestForm.functions.set()

@dp.message_handler(state=RequestForm.functions)
async def set_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await message.answer("📞 <b>Как с вами связаться?</b> (укажите Telegram, телефон или почту)", parse_mode="HTML")
    await RequestForm.contact.set()

@dp.message_handler(state=RequestForm.contact)
async def set_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("📸 <b>Хотите прикрепить фото/видео/ссылку о вашем проекте?</b> Просто отправьте это сообщением или напишите 'нет'", parse_mode="HTML")
    await RequestForm.media.set()

@dp.message_handler(state=RequestForm.media, content_types=types.ContentTypes.ANY)
async def set_media(message: Message, state: FSMContext):
    await state.update_data(media=message.text if message.text else "[медиа]")
    data = await state.get_data()
    text = (
        "📥 <b>Новая заявка:</b>\n"
        f"Бизнес: {data['business']}\n"
        f"Тип бота: {data['bot_type']}\n"
        f"Функции: {data['functions']}\n"
        f"Контакт: {data['contact']}\n"
        f"Дополнительно: {data['media']}"
    )
    await bot.send_message(chat_id=OWNER_ID, text=text, parse_mode="HTML")
    await message.answer("✨ Спасибо! Я передала всё разработчику. Он скоро с вами свяжется. 🤍")
    await state.finish()

@dp.message_handler()
async def fallback(message: Message):
    await message.answer("🌸 Просто напишите /request, если хотите создать бота, или задай мне любой вопрос — я постараюсь помочь! 💌")

if __name__ == "__main__":
    from aiogram import executor
    executor.start_polling(dp, skip_updates=True)
