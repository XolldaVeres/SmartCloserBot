# ================================
#  SmartCloserBot — MVP
#  Упрощённый запуск под Docker
#  Без OpenAI / без Google Sheets
# ================================

import os
import asyncio
import logging
from datetime import datetime

import aiohttp
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

# --- ENV ---
load_dotenv()

TOKEN = os.getenv("TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

YANDEX_API_KEY = os.getenv("YANDEX_API_KEY", "")
YANDEX_MODEL = os.getenv(
    "YANDEX_MODEL",
    "gpt://b1gv7cakhjte8jqbjhv1/yandexgpt/rc"
)

if not TOKEN:
    raise RuntimeError("❌ TOKEN не задан в .env")

# --- BOT ---
bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

# --- HELPERS ---
def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ================================
# FSM
# ================================
class LeadForm(StatesGroup):
    name = State()
    contact = State()


# ================================
# KEYBOARDS
# ================================
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
            [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
            [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
            [InlineKeyboardButton(text="🤖 Демо ИИ", callback_data="ai_demo")],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_home")]
        ]
    )


# ================================
# START
# ================================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    name = msg.from_user.first_name or "друг"

    text = (
        f"👋 Привет, {name}!\n\n"
        "Это SmartCloserBot — демонстрация Telegram-бота.\n"
        "Можешь посмотреть примеры, тарифы или пообщаться с ИИ.\n\n"
        "Если нужен бот под бизнес — оставь заявку."
    )

    await msg.answer(text, reply_markup=main_menu())


@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Главное меню:", reply_markup=main_menu())


# ================================
# STATIC SECTIONS
# ================================
@router.callback_query(F.data == "portfolio")
async def portfolio_handler(call: CallbackQuery):
    await call.message.answer(
        "📂 <b>Примеры ботов</b>\n\n"
        "• Боты для заявок\n"
        "• ИИ-ассистенты\n"
        "• Меню, кнопки, сценарии\n\n"
        "Готов сделать под твою нишу.",
        reply_markup=back_menu(),
    )


@router.callback_query(F.data == "prices")
async def prices_handler(call: CallbackQuery):
    await call.message.answer(
        "💰 <b>Тарифы</b>\n\n"
        "• Простой бот — от 1 500 ₽\n"
        "• Бот для заявок — от 4 000 ₽\n"
        "• ИИ-ассистент — от 10 000 ₽",
        reply_markup=back_menu(),
    )


# ================================
# LEAD FORM
# ================================
@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await call.message.answer("Как тебя зовут?")


@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(LeadForm.contact)
    await msg.answer("Оставь контакт (@username или телефон)")


@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    name = data.get("name", "—")
    contact = msg.text.strip()

    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {name}\n"
        f"📲 Контакт: {contact}\n"
        f"🕒 {now_str()}"
    )

    if OWNER_ID:
        await bot.send_message(OWNER_ID, text)

    await msg.answer("✅ Спасибо! Я свяжусь с тобой.", reply_markup=main_menu())
    await state.clear()
# ================================
# YANDEX GPT
# ================================
async def yandex_gpt_request(prompt: str) -> str:
    if not YANDEX_API_KEY:
        return "⚠️ Yandex API key не задан. ИИ временно недоступен."

    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {
        "Authorization": f"Api-Key {YANDEX_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "modelUri": YANDEX_MODEL,
        "completionOptions": {
            "stream": False,
            "temperature": 0.6,
            "maxTokens": 300,
        },
        "messages": [
            {
                "role": "system",
                "text": (
                    "Ты деловой Telegram-ассистент.\n"
                    "Отвечай коротко и по делу (2–4 предложения).\n"
                    "Фокус: бизнес, автоматизация, Telegram-боты.\n"
                    "Без воды и лишних эмоций."
                ),
            },
            {
                "role": "user",
                "text": prompt,
            },
        ],
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=30) as resp:
                if resp.status != 200:
                    return "⚠️ Ошибка при обращении к Yandex GPT."
                data = await resp.json()
                return (
                    data["result"]["alternatives"][0]["message"]["text"].strip()
                )
    except Exception as e:
        logging.error(f"[YANDEX GPT ERROR] {e}")
        return "⚠️ Сейчас ИИ недоступен. Попробуй позже."


# ================================
# AI DEMO
# ================================
@router.callback_query(F.data == "ai_demo")
async def ai_demo_info(call: CallbackQuery):
    await call.message.answer(
        "🤖 <b>Демо ИИ</b>\n\n"
        "Напиши любой вопрос про бизнес или Telegram-ботов.\n"
        "Я отвечу в формате делового ассистента.",
        reply_markup=back_menu(),
    )


@router.message()
async def ai_free_chat(msg: Message, state: FSMContext):
    # если пользователь сейчас в FSM — не мешаем
    if await state.get_state() is not None:
        return

    text = (msg.text or "").strip()
    if not text:
        return

    reply = await yandex_gpt_request(text)
    await msg.answer(reply)


# ================================
# RESET
# ================================
@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Сбросил состояние. Можно начинать заново — /start")


# ================================
# MAIN
# ================================
async def main():
    logging.info("🚀 SmartCloserBot запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
