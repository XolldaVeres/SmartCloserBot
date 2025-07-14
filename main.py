import os
import logging
import openai
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID"))  # твой Telegram user ID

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
    [InlineKeyboardButton(text="✉️ Хочу такого же", callback_data="leadbot")]
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    await message.answer(
        "<b>Привет!</b> Я — SmartCloserBot 🤖\n\n"
        "Я умею отвечать, продавать, впечатлять. Жми кнопки — и увидишь сам!",
        reply_markup=keyboard
    )

@router.callback_query(F.data == "leadbot")
async def start_lead_collection(callback: CallbackQuery):
    await callback.message.answer("✍️ Расскажи немного о себе. Чем ты занимаешься?")
    dp.middleware.outer_middleware(lambda handler: collect_info(handler, callback.from_user.id))

user_states = {}

async def collect_info(handler, user_id):
    async def wrapper(event, data):
        msg = event.text.strip()
        state = user_states.get(user_id, {})

        if 'step' not in state:
            state['step'] = 1
            state['answers'] = [msg]
            user_states[user_id] = state
            await event.answer("🤖 Что ты хочешь, чтобы бот делал за тебя?")
            return

        if state['step'] == 1:
            state['answers'].append(msg)
            state['step'] = 2
            await event.answer("🎨 Есть ли пожелания к стилю, функциям, ИИ?")
            return

        if state['step'] == 2:
            state['answers'].append(msg)
            state['step'] = 3
            await event.answer("💰 У тебя есть примерный бюджет или нужна консультация?")
            return

        if state['step'] == 3:
            state['answers'].append(msg)
            user_states.pop(user_id)
            summary = (
                f"📥 <b>Новая заявка:</b>\n"
                f"👤 Пользователь: @{event.from_user.username or 'нет username'}\n"
                f"\n"
                f"1. Бизнес: {state['answers'][0]}\n"
                f"2. Что нужно: {state['answers'][1]}\n"
                f"3. Пожелания: {state['answers'][2]}\n"
                f"4. Бюджет: {msg}"
            )
            await event.answer("✅ Спасибо! Я передам всё разработчику и скоро свяжемся.")
            await bot.send_message(OWNER_ID, summary)
        else:
            await handler(event, data)

    return wrapper

@router.message(F.text)
async def fallback(message: Message):
    await message.answer("🤖 Нажми /start или воспользуйся кнопками в меню.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
