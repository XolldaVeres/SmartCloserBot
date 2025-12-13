# ================================
#  BOT MAKER — ПОРТФОЛИО-БОТ
#  Кейсы, тарифы, заявки, ИИ-демо
# ================================

import os
import json
import asyncio
import logging
from datetime import datetime

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import (
    Message,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from openai import OpenAI
import gspread
from gspread.exceptions import WorksheetNotFound

# -------------------------
#   ENV
# -------------------------
load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    raise ValueError("❗ Заполни .env полностью")

# -------------------------
#   BASE
# -------------------------
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

client_ai = OpenAI(api_key=OPENAI_API_KEY)
gc = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = gc.open_by_url(GOOGLE_SHEET_URL)

logging.basicConfig(level=logging.INFO)

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

# -------------------------
#   FSM
# -------------------------
class LeadForm(StatesGroup):
    name = State()
    contact = State()

# -------------------------
#   KEYBOARDS
# -------------------------
def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📂 Кейсы", callback_data="cases")],
        [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
        [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="🤖 Демо ИИ-бота", callback_data="ai_demo")],
        [InlineKeyboardButton(text="🌐 Мой сайт", url="https://xolldaveres.github.io/#top")],
    ])

def back_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_home")]]
    )

# -------------------------
#   START
# -------------------------
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    name = msg.from_user.first_name or "друг"
    caption = (
        f"👋 Привет, {name}!\n\n"
        "Это мой портфолио-бот по Telegram-автоматизации.\n"
        "Здесь — реальные кейсы, тарифы и заявка.\n\n"
        "Если нужен бот под твою задачу — просто нажми «Оставить заявку»."
    )

    logo = "images/photo1.jpg"
    if os.path.exists(logo):
        await msg.answer_photo(FSInputFile(logo), caption=caption, reply_markup=main_menu())
    else:
        await msg.answer(caption, reply_markup=main_menu())

@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Что смотрим дальше?", reply_markup=main_menu())
# -------------------------
#   CASES
# -------------------------
@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    cases = [
        {
            "text": (
                "<b>Кейс: Telegram-бот для частного мастера (массаж)</b>\n\n"
                "Клиент — частный мастер.\n"
                "Договорились о боте при личной встрече.\n\n"
                "<b>Задача:</b>\n"
                "— упростить запись клиентов\n"
                "— собрать услуги и цены в одном месте\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с меню, кнопками и базовой логикой.\n\n"
                "<b>Срок:</b> 1–2 дня."
            ),
            "images": [
                "images/cases/case1_bot.jpg",
                "images/cases/case1_payment.jpg",
                "images/cases/case1_chat.jpg",
            ],
        }
    ]

    for case in cases:
        first = True
        for img in case["images"]:
            if os.path.exists(img):
                await call.message.answer_photo(
                    FSInputFile(img),
                    caption=case["text"] if first else None
                )
                first = False

    await call.message.answer(
        "Если нужен похожий бот — нажми «Оставить заявку».",
        reply_markup=back_menu()
    )

# -------------------------
#   PRICES
# -------------------------
@router.callback_query(F.data == "prices")
async def prices_handler(call: CallbackQuery):
    text = (
        "💰 <b>Тарифы</b>\n\n"
        "🟢 Простой бот — от 1 500 ₽\n"
        "🔵 Бот для заявок — от 4 000 ₽\n"
        "🟠 Продвинутый бот — от 8 000 ₽\n"
        "🟣 ИИ-ассистент — от 10 000 ₽\n\n"
        "Можно собрать решение под бюджет."
    )
    await call.message.answer(text, reply_markup=back_menu())

# -------------------------
#   LEAD FORM
# -------------------------
@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await call.message.answer("Как тебя зовут?")

@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(LeadForm.contact)
    await msg.answer("Оставь контакт (телефон или @username)")

@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    await msg.answer(
        "Спасибо! Я свяжусь с тобой.",
        reply_markup=main_menu()
    )
    await state.clear()

# -------------------------
#   AI DEMO
# -------------------------
@router.callback_query(F.data == "ai_demo")
async def ai_demo(call: CallbackQuery):
    await call.message.answer(
        "Напиши вопрос — я отвечу как деловой ИИ-ассистент.",
        reply_markup=back_menu()
    )

@router.message()
async def ai_chat(msg: Message):
    if not msg.text:
        return
    await msg.answer("Демо-режим. Здесь может быть ИИ-ассистент.")

# -------------------------
#   LAUNCH
# -------------------------
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
