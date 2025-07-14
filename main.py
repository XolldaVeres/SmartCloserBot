import os
import logging
import openai
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.media_group import MediaGroupBuilder
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = os.getenv("OWNER_ID")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY

keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🧠 Что умеет бот", callback_data="features")],
    [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="🙌 Почему со мной легко", callback_data="trust")],
    [InlineKeyboardButton(text="❓ Есть вопрос — задай", callback_data="ask")],
    [InlineKeyboardButton(text="📸 Примеры фото", callback_data="photos")],
    [InlineKeyboardButton(text="✉️ Хочу такого же", callback_data="lead")]
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await message.answer_photo(
            photo=FSInputFile(photo_path),
            caption=(
                "🤖 <b>Привет! Я — SmartCloserBot</b>\n\n"
                "Я не просто бот. Я — твой ассистент, продавец и презентация в одном.\n"
                "Готов показать, как Telegram-бот может работать за тебя:\n\n"
                "• Отвечать клиентам 24/7\n"
                "• Продавать без усилий\n"
                "• Делать рассылки, презентации, принимать заявки\n\n"
                "Ты занят бизнесом — я занят клиентом 🤝\n"
                "📍 Жми на кнопки и посмотри сам 👇"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer("📸 Стартовое фото не найдено. Пожалуйста, добавь файл в папку images/photo1.jpg.")

@router.callback_query(F.data == "features")
async def features(callback: CallbackQuery):
    await callback.message.answer(
        "⚙️ <b>Что умеет такой бот:</b>\n"
        "• 💬 Автоответы на вопросы\n"
        "• 🧠 ИИ-ассистент 24/7\n"
        "• 🔥 Продаёт без продавца\n"
        "• 📸 Показывает фото/товар\n"
        "• 📦 Принимает заявки\n"
        "• 📣 Делает рассылки\n"
        "• 🎯 Всё настраивается под бизнес"
    )

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💼 <b>Мои услуги:</b>\n\n"
        "🔹 Бот-презентация — от 5 000 ₽\n"
        "🔹 Бот-ассистент с ИИ — от 10 000 ₽\n"
        "🔹 Бот-продажник / автоворонка — от 10 000 ₽\n"
        "🔹 Бот-рассылка + автоворонка — от 15 000 ₽\n\n"
        "✨ Всё под ключ, заботливо, с сопровождением. Ты просто получаешь готовый результат."
    )

@router.callback_query(F.data == "trust")
async def trust(callback: CallbackQuery):
    await callback.message.answer(
        "🙌 <b>Почему со мной легко работать:</b>\n\n"
        "✅ Без шаблонов — каждый бот как личный проект\n"
        "✅ Говорю по-человечески, а не только кодом\n"
        "✅ Всегда на связи — даже после запуска\n"
        "✅ Думаю не только про бота, но и про твой результат\n\n"
        "📬 Если финансы ограничены — напиши. Иногда я могу помочь по-дружески 🤝"
    )

@router.callback_query(F.data == "photos")
async def photos(callback: CallbackQuery):
    media = MediaGroupBuilder()
    found = False
    for i in range(1, 10):
        path = f"images/photo{i}.jpg"
        if os.path.exists(path):
            media.add(type="photo", media=FSInputFile(path))
            found = True
    if found:
        await callback.message.answer_media_group(media.build())
    else:
        await callback.message.answer("❌ Фото не найдены. Добавь изображения в папку images/")

@router.callback_query(F.data == "ask")
async def ask_ai(callback: CallbackQuery):
    await callback.message.answer("🧠 Напиши свой вопрос — я (ИИ) всё объясню просто и по делу!")

@router.message(F.text)
async def gpt_answer(message: Message):
    if message.text.lower().startswith("/"):
        return
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": (
                    "Ты — Telegram-бот-презентация. Отвечай красиво, уверенно, с заботой. "
                    "Помоги клиенту понять, зачем ему бот, как он помогает, и веди к покупке без давления."
                )},
                {"role": "user", "content": message.text}
            ],
            temperature=0.7,
            max_tokens=500
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception:
        await message.answer("⚠️ ИИ временно недоступен. Попробуй чуть позже.")

# Заявка от клиента
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

class LeadForm(StatesGroup):
    name = State()
    needs = State()
    budget = State()

@router.callback_query(F.data == "lead")
async def start_lead(callback: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await callback.message.answer("✍️ Напиши, как тебя зовут и чем ты занимаешься?")

@router.message(LeadForm.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(LeadForm.needs)
    await message.answer("💡 Что тебе нужно от бота? Что он должен уметь делать?")

@router.message(LeadForm.needs)
async def get_needs(message: Message, state: FSMContext):
    await state.update_data(needs=message.text)
    await state.set_state(LeadForm.budget)
    await message.answer("💰 Есть ли примерный бюджет или ожидания по цене?")

@router.message(LeadForm.budget)
async def get_budget(message: Message, state: FSMContext):
    await state.update_data(budget=message.text)
    data = await state.get_data()
    await state.clear()

    # Отправляем заявку тебе в Telegram
    if OWNER_ID:
        try:
            text = (
                "📩 <b>Новая заявка от клиента:</b>\n\n"
                f"👤 Имя / проект: {data['name']}\n"
                f"🎯 Что нужно: {data['needs']}\n"
                f"💸 Бюджет / ожидания: {data['budget']}\n"
                f"🆔 Telegram ID: <code>{message.from_user.id}</code>"
            )
            await bot.send_message(int(OWNER_ID), text)
        except Exception:
            pass

    await message.answer("✅ Спасибо! Я всё записал и скоро свяжусь с тобой.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
