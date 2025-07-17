import os
import json
import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InputMediaPhoto, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import Router
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

client = OpenAI(api_key=OPENAI_API_KEY)

memory_file = "memory.json"
if not os.path.exists(memory_file):
    with open(memory_file, "w") as f:
        json.dump({}, f)

with open(memory_file, "r") as f:
    user_memory = json.load(f)


class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()


@router.message(F.text == "/start")
async def start_handler(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    photo = FSInputFile("images/photo2.jpg")
    buttons = [
        [InlineKeyboardButton(text="Оставить заявку", callback_data="form")],
        [InlineKeyboardButton(text="Отзывы", callback_data="feedback")]
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    if user_id not in user_memory:
        user_memory[user_id] = {
            "greeted": True,
            "name": message.from_user.first_name,
            "interests": []
        }
        with open(memory_file, "w") as f:
            json.dump(user_memory, f)
        text = f"<b>Привет, я Элиан — умный Telegram-ассистент 🤖</b>\n\nЯ помогу:\n• Красиво презентовать твой продукт\n• Ответить на любые вопросы клиента\n• Принять заявку и передать тебе 📩\n• Поднять доверие, выделиться среди конкурентов ✨\n\n<b>Хочешь такого себе?</b> Нажми кнопку 👇"
    else:
        text = f"<b>Снова рада видеть тебя, {message.from_user.first_name}!</b>\nГотова помочь с любым вопросом 😊"

    await message.answer_photo(photo=photo, caption=text, reply_markup=keyboard)


@router.callback_query(F.data == "form")
async def start_form(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("1. Как тебя зовут?")
    await state.set_state(Form.name)


@router.message(Form.name)
async def form_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("2. Какой у тебя бизнес или проект?")
    await state.set_state(Form.business)


@router.message(Form.business)
async def form_business(message: types.Message, state: FSMContext):
    await state.update_data(business=message.text)
    await message.answer("3. Какую цель хочешь достичь с ботом?")
    await state.set_state(Form.goal)


@router.message(Form.goal)
async def form_goal(message: types.Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await message.answer("4. Какие функции тебе нужны в боте?")
    await state.set_state(Form.functions)


@router.message(Form.functions)
async def form_functions(message: types.Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await message.answer("5. Оставь свой номер или Telegram для связи")
    await state.set_state(Form.contacts)


@router.message(Form.contacts)
async def form_contacts(message: types.Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await message.answer("6. Пришли фото или видео для заявки (если есть). Если ничего не хочешь добавлять — просто напиши любой текст.")
    await state.set_state(Form.media)


@router.message(Form.media, F.photo)
async def form_media(message: types.Message, state: FSMContext):
    media = message.photo[-1].file_id
    data = await state.get_data()
    media_list = data.get("media", [])
    media_list.append(media)
    await state.update_data(media=media_list)


@router.message(Form.media, F.text)
async def form_media_finish(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await send_summary(message, data)
    await state.clear()


async def send_summary(message, data):
    media = data.get("media", [])
    name = data.get("name", "")
    business = data.get("business", "")
    goal = data.get("goal", "")
    functions = data.get("functions", "")
    contacts = data.get("contacts", "")

    text = f"<b>Новая заявка:</b>\n"
    text += f"<b>Имя клиента:</b> {message.from_user.first_name}\n"
    text += f"<b>Имя:</b> {name}\n"
    text += f"<b>Бизнес:</b> {business}\n"
    text += f"<b>Цель:</b> {goal}\n"
    text += f"<b>Функции:</b> {functions}\n"
    text += f"<b>Контакты:</b> {contacts}"

    if media:
        if len(media) > 1:
            album = [InputMediaPhoto(media=m) for m in media]
            await bot.send_media_group(chat_id=OWNER_ID, media=album)
            await bot.send_message(chat_id=OWNER_ID, text=text)
        else:
            await bot.send_photo(chat_id=OWNER_ID, photo=media[0], caption=text)
    else:
        await bot.send_message(chat_id=OWNER_ID, text=text)


@router.callback_query(F.data == "feedback")
async def feedback_handler(callback: types.CallbackQuery):
    folder = "images/reviews"
    files = sorted(os.listdir(folder))
    media = [FSInputFile(f"{folder}/{f}") for f in files[:10]]
    album = [types.InputMediaPhoto(media=f) for f in media]
    await callback.message.answer_media_group(album)


@router.message()
async def ai_reply(message: types.Message):
    user_id = str(message.from_user.id)
    user_data = user_memory.get(user_id, {})
    name = user_data.get("name", message.from_user.first_name)
    interests = user_data.get("interests", [])

    keywords = ["газет", "книг", "пират", "барбекю", "машин", "море", "отдых", "дизайн", "игра", "фото"]
    text = message.text.lower()
    for word in keywords:
        if word in text and word not in interests:
            interests.append(word)

    user_memory[user_id] = {"name": name, "interests": interests, "greeted": True}
    with open(memory_file, "w") as f:
        json.dump(user_memory, f)

    if text in ["привет", "здравствуй", "добрый день"]:
        await message.answer(f"С возвращением, {name}! Чем могу помочь?")
        return

    context = f"Ты — тёплый Telegram-ассистент по имени Элиан. Пользователь {name} интересуется: {', '.join(interests)}. Общайся дружелюбно, с эмодзи, шути мягко, пиши без шаблонов и не повторяйся."

    try:
        completion = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": context},
                {"role": "user", "content": message.text}
            ]
        )
        response = completion.choices[0].message.content
        await message.answer(response)
    except Exception:
        await message.answer("Извини, сейчас не могу ответить 😢")


if __name__ == "__main__":
    async def main():
        await dp.start_polling(bot)
    asyncio.run(main())
