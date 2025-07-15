import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Создание бота и диспетчера
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())


# Состояния для сбора заявок
class RequestForm(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    links = State()
    contacts = State()


# Кнопки
menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📍 Примеры фото"), KeyboardButton(text="📩 Оставить заявку")],
        [KeyboardButton(text="💬 Есть вопрос — задай"), KeyboardButton(text="🔥 Хочу такого же")]
    ],
    resize_keyboard=True
)


@dp.message(F.text == "/start")
async def start(message: Message):
    text = (
        "👋 Добро пожаловать, босс!\n\n"
        "Я — Элиан, ваш персональный Telegram-ассистент.\n"
        "Создаю ботов, которые:\n"
        "• 📥 принимают заявки\n"
        "• 📣 продают 24/7 без вашего участия\n"
        "• 💬 ведут переписку с клиентами\n"
        "• 📊 показывают примеры, фото и выгоды\n\n"
        "👇 Выберите, с чего начнём:"
    )
    photo = FSInputFile("images/photo1.jpg")
    await message.answer_photo(photo=photo, caption=text, reply_markup=menu)


@dp.message(F.text == "📍 Примеры фото")
async def send_examples(message: Message):
    await message.answer("Скоро здесь появятся примеры ботов и кейсы. Пока в разработке.")


@dp.message(F.text == "📩 Оставить заявку")
async def leave_request(message: Message, state: FSMContext):
    await message.answer("Как мне к вам обращаться, босс? (Ваше имя или имя компании)")
    await state.set_state(RequestForm.name)


@dp.message(RequestForm.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Что вам нужно создать, босс? (Например: Telegram-бот для продаж, ИИ-ассистент, чат-бот для сайта)")
    await state.set_state(RequestForm.service)


@dp.message(RequestForm.service)
async def get_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("Какая ориентировочная цена, которую вы готовы вложить? (Например: 10 000 ₽ или бюджет не определён)")
    await state.set_state(RequestForm.price)


@dp.message(RequestForm.price)
async def get_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("Когда хотите запустить проект? (Например: срочно, в течение недели, до конца месяца)")
    await state.set_state(RequestForm.deadline)


@dp.message(RequestForm.deadline)
async def get_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Есть ли ссылки, файлы, идеи? (Если нет — напишите «нет»)")
    await state.set_state(RequestForm.links)


@dp.message(RequestForm.links)
async def get_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("Оставьте ваш контакт — телефон, Telegram или email. (чтобы я мог связаться с вами)")
    await state.set_state(RequestForm.contacts)


@dp.message(RequestForm.contacts)
async def finish_request(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    data = await state.get_data()

    text = (
        "<b>📩 Новая заявка от клиента:</b>\n\n"
        f"<b>Имя:</b> {data['name']}\n"
        f"<b>Услуга:</b> {data['service']}\n"
        f"<b>Бюджет:</b> {data['price']}\n"
        f"<b>Сроки:</b> {data['deadline']}\n"
        f"<b>Ссылки/материалы:</b> {data['links']}\n"
        f"<b>Контакты:</b> {data['contacts']}\n"
    )

    await message.answer("✅ Спасибо, босс! Я приняла вашу заявку и скоро свяжусь.")
    OWNER_ID = int(os.getenv("OWNER_ID"))
    await bot.send_message(chat_id=OWNER_ID, text=text)
    await state.clear()


@dp.message(F.text == "💬 Есть вопрос — задай")
async def handle_question(message: Message):
    await message.answer("Босс, можете задать любой вопрос — я с радостью помогу.")


@dp.message(F.text == "🔥 Хочу такого же")
async def handle_want_same(message: Message):
    await message.answer("Просто напишите «Хочу такого же бота» и я расскажу, как мы можем адаптировать решение под ваш бизнес.")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
