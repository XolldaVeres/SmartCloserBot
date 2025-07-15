from aiogram import Bot, Dispatcher, types
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, Message
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import asyncio
import os
import openai

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai.api_key = OPENAI_API_KEY

# Состояния для анкеты
class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    files = State()
    contacts = State()

# Кнопки под стартом
start_buttons = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="💬 Задать вопрос", callback_data="ask")],
    [InlineKeyboardButton(text="📌 Оставить заявку", callback_data="apply")],
    [InlineKeyboardButton(text="⚙️ Что ты умеешь?", callback_data="skills")]
])

# Приветствие
@dp.message(commands=["start"])
async def start(message: Message):
    photo = FSInputFile("images/photo1.jpg")
    text = (
        "👋 <b>Привет, босс!</b>\n\n"
        "Я <b>SmartCloser</b> — умный Telegram-ассистент, который собирает заявки и отвечает как профи.\n\n"
        "Нажми кнопку, чтобы оставить заявку, задать вопрос или узнать, что я умею."
    )
    await bot.send_photo(
        chat_id=message.chat.id,
        photo=photo,
        caption=text,
        reply_markup=start_buttons
    )

# Ответ на "что ты умеешь"
@dp.callback_query(lambda c: c.data == "skills")
async def skills(callback: types.CallbackQuery):
    await callback.message.answer(
        "🤖 Я умею:\n"
        "• Отвечать на вопросы клиента с помощью ИИ\n"
        "• Представлять ваши услуги 24/7\n"
        "• Собрать заявку и отправить вам\n"
        "• Работать как сайт, помощник и менеджер одновременно\n"
        "• Создавать ощущение, что ваш бизнес — премиум уровня"
    )
    await callback.answer()

# Запуск анкеты
@dp.callback_query(lambda c: c.data == "apply")
async def apply(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Как вас зовут? (пример: Андрей)")
    await state.set_state(Form.name)
    await callback.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Что вы хотите заказать? (пример: Telegram-бот)")
    await state.set_state(Form.service)

@dp.message(Form.service)
async def form_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("На какую сумму рассчитываете? (пример: 20 000₽)")
    await state.set_state(Form.price)

@dp.message(Form.price)
async def form_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("В какие сроки нужно? (пример: 5 дней)")
    await state.set_state(Form.deadline)

@dp.message(Form.deadline)
async def form_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("Прикрепите файлы, фото или ссылки (или напишите 'нет'):")
    await state.set_state(Form.files)

@dp.message(Form.files)
async def form_files(message: Message, state: FSMContext):
    await state.update_data(files=message.text)
    await message.answer("И последний шаг — как с вами связаться? (номер, ник, почта и т.п.)")
    await state.set_state(Form.contacts)

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    data = await state.get_data()
    text = (
        f"<b>Новая заявка от бота SmartCloser</b> 🧠\n\n"
        f"👤 Имя: {data['name']}\n"
        f"🛠 Услуга: {data['service']}\n"
        f"💸 Бюджет: {data['price']}\n"
        f"⏱ Сроки: {data['deadline']}\n"
        f"📎 Файлы/ссылки: {data['files']}\n"
        f"📞 Контакты: {data['contacts']}"
    )
    await bot.send_message(OWNER_ID, text)
    await message.answer("Спасибо, босс! Я отправил вашу заявку.")
    await state.clear()

# AI-ответ
@dp.message()
async def ai_response(message: Message):
    if message.text.startswith("/"):
        return
    try:
        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты вежливый и уверенный Telegram-ассистент по имени SmartCloser. Ты обращаешься к собеседнику как 'босс', отвечаешь кратко, по делу, но живо. Не пиши 'здравствуйте' каждый раз."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = completion.choices[0].message["content"]
        await message.answer(reply)
    except Exception as e:
        await message.answer("❌ Что-то пошло не так. Я скоро всё исправлю.")

# Запуск
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
