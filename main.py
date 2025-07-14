import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import CommandStart, StateFilter
from openai import AsyncOpenAI
import os
import re

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = os.getenv("OWNER_ID") or "908127191"  # Подставь свой ID

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

memory_db = {}

class Form(StatesGroup):
    step1 = State()
    step2 = State()
    step3 = State()
    step4 = State()
    step5 = State()
    step6 = State()

start_buttons = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="💬 Просто пообщаться", callback_data="chat")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="start_form")],
])

def is_garbage(text):
    if not text or len(text) < 3:
        return True
    if len(re.findall(r"[a-zA-Zа-яА-Я]", text)) / len(text) < 0.5:
        return True
    if len(set(text)) < 3:
        return True
    if re.fullmatch(r"[;,.!?\-+=_(){}\[\]<>@#$%^&*]+", text):
        return True
    return False

@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer_photo(
        photo=types.FSInputFile("images/photo1.jpg"),
        caption=(
            "Привет! Я SmartCloser —\n"
            "Я представляю услуги умных Telegram-ботов.\n"
            "Могу рассказать, подсказать и даже развлечь 😊\n\n"
            "Нажми кнопку ниже или просто напиши сообщение ✍️"
        ),
        reply_markup=start_buttons
    )

@dp.callback_query(F.data == "services")
async def services_info(callback: types.CallbackQuery):
    await callback.message.answer(
        "💡 *Наши услуги и цены:*
\n• Бот-презентация: 10 000 ₽
• Бот-продажник с ИИ: 20 000–50 000 ₽
• Бот-рассыльщик: 15 000–25 000 ₽\n\nВсе боты настраиваются под задачу. Показать примеры? 😊"
    )

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: types.CallbackQuery):
    await callback.message.answer("Напиши что угодно — я постараюсь ответить 😊")

@dp.callback_query(F.data == "start_form")
async def start_form(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Франшиза детского сада», «Приёмка квартир» и т.д.)")
    await state.set_state(Form.step1)

@dp.message(StateFilter(Form.step1))
async def form_step1(message: Message, state: FSMContext):
    if is_garbage(message.text):
        return await message.answer("Пожалуйста, напишите чуть подробнее ✍️")
    await state.update_data(step1=message.text)
    await message.answer("2️⃣ Что вы хотите от бота? (Собирать заявки, продавать, показать примеры)")
    await state.set_state(Form.step2)

@dp.message(StateFilter(Form.step2))
async def form_step2(message: Message, state: FSMContext):
    if is_garbage(message.text):
        return await message.answer("Можете описать чуть яснее? 😊")
    await state.update_data(step2=message.text)
    await message.answer("3️⃣ Что для вас главное? (Доверие, простота, автоматизация и т.д.)")
    await state.set_state(Form.step3)

@dp.message(StateFilter(Form.step3))
async def form_step3(message: Message, state: FSMContext):
    if is_garbage(message.text):
        return await message.answer("Чуть понятнее, пожалуйста 🙏")
    await state.update_data(step3=message.text)
    await message.answer("4️⃣ Есть ли фото, видео или тексты? Напишите — «да» или «нет»")
    await state.set_state(Form.step4)

@dp.message(StateFilter(Form.step4))
async def form_step4(message: Message, state: FSMContext):
    await state.update_data(step4=message.text)
    await message.answer("5️⃣ Хочешь, чтобы ИИ помогал отвечать? Напишите — «да» или «нет»")
    await state.set_state(Form.step5)

@dp.message(StateFilter(Form.step5))
async def form_step5(message: Message, state: FSMContext):
    await state.update_data(step5=message.text)
    await message.answer("6️⃣ Укажите примерный бюджет или ожидания по затратам")
    await state.set_state(Form.step6)

@dp.message(StateFilter(Form.step6))
async def form_step6(message: Message, state: FSMContext):
    await state.update_data(step6=message.text)
    data = await state.get_data()

    summary = f"📩 Новая заявка от @{message.from_user.username or message.from_user.id}:
"
    for i in range(1, 7):
        summary += f"{i}. {data.get(f'step{i}', '')}\n"

    await message.answer("Спасибо! Я передал заявку. Мы свяжемся с вами 📬")
    await bot.send_message(chat_id=OWNER_ID, text=summary)
    memory_db[message.from_user.id] = data
    await state.clear()

@dp.message()
async def fallback(message: Message):
    if is_garbage(message.text):
        return await message.answer("Давайте поговорим подробнее — я вас не понял 😅")

    memory_db.setdefault(message.from_user.id, {})
    prompt = f"Ты умный Telegram-бот. Пользователь написал: \"{message.text}\". Ответь дружелюбно, кратко и полезно."
    response = await openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )
    await message.answer(response.choices[0].message.content)

if __name__ == '__main__':
    asyncio.run(dp.start_polling(bot))
