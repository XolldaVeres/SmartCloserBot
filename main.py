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
    FSInputFile,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.utils.media_group import MediaGroupBuilder

# =========================
# ENV
# =========================
load_dotenv()

TOKEN = os.getenv("TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)

YANDEX_API_KEY = os.getenv("YANDEX_API_KEY", "").strip()
YANDEX_MODEL = os.getenv("YANDEX_MODEL", "").strip()
YANDEX_TIMEOUT_SEC = int(os.getenv("YANDEX_TIMEOUT_SEC", "30") or 30)

if not TOKEN:
    raise RuntimeError("❌ TOKEN не задан")

# =========================
# LOGGING
# =========================
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# =========================
# BOT INIT
# =========================
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

# =========================
# FSM
# =========================
class LeadForm(StatesGroup):
    name = State()
    contact = State()

# =========================
# MENUS
# =========================
def main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
            [InlineKeyboardButton(text="📌 Кейсы", callback_data="cases")],
            [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
            [InlineKeyboardButton(text="⭐ Отзывы", callback_data="feedback")],
            [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
            [InlineKeyboardButton(text="🤖 Демо ИИ-бота", callback_data="ai_demo")],
            [InlineKeyboardButton(text="🌐 Мой сайт", url="https://xolldaveres.github.io/#top")],
        ]
    )

def back_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_home")]]
    )

# =========================
# START
# =========================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()

    caption = (
        f"👋 Привет, {msg.from_user.first_name or 'друг'}!\n\n"
        "Я проектирую Telegram-ботов для бизнеса.\n\n"
        "Боты принимают заявки, отвечают клиентам и экономят время.\n"
        "Здесь можно посмотреть примеры, кейсы и формат работы.\n\n"
        "Если хочешь обсудить задачу — оставь заявку."
    )

    photo = "images/photo1.jpg"
    if os.path.exists(photo):
        await msg.answer_photo(FSInputFile(photo), caption=caption, reply_markup=main_menu())
    else:
        await msg.answer(caption, reply_markup=main_menu())

@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Чем могу помочь?", reply_markup=main_menu())

# =========================
# PORTFOLIO
# =========================
@router.callback_query(F.data == "portfolio")
async def portfolio(call: CallbackQuery):
    await call.message.answer(
        "📂 <b>Примеры проектов</b>\n\n"
        "• Боты для записи\n"
        "• Боты для приёма заявок\n"
        "• ИИ-ассистенты\n\n"
        "Каждый проект — под задачу бизнеса.",
        reply_markup=back_menu()
    )

# =========================
# CASES
# =========================
@router.callback_query(F.data == "cases")
async def cases(call: CallbackQuery):
    album = MediaGroupBuilder(
        caption="<b>Кейс</b>\nTelegram-бот для услуг.\nСбор заявок без переписки."
    )

    imgs = [
        "images/cases/case1_bot.jpg",
        "images/cases/case1_chat.jpg",
    ]

    added = 0
    for img in imgs:
        if os.path.exists(img):
            album.add_photo(FSInputFile(img))
            added += 1

    if added:
        await call.message.answer_media_group(album.build())

    await call.message.answer("Нужен похожий бот — оставь заявку.", reply_markup=back_menu())

# =========================
# PRICES
# =========================
@router.callback_query(F.data == "prices")
async def prices(call: CallbackQuery):
    await call.message.answer(
        "💼 <b>Формат работы</b>\n\n"
        "Решение под конкретную задачу.\n"
        "Стоимость зависит от объёма и логики.\n\n"
        "Сначала цель — потом реализация.",
        reply_markup=back_menu()
    )

# =========================
# FEEDBACK
# =========================
@router.callback_query(F.data == "feedback")
async def feedback(call: CallbackQuery):
    await call.message.answer(
        "Отзывы показываю при личном общении.\n"
        "Могу прислать примеры проектов.",
        reply_markup=back_menu()
    )

# =========================
# LEAD FORM
# =========================
@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await call.message.answer("✍️ Как тебя зовут?")

@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(LeadForm.contact)
    await msg.answer("📲 Оставь контакт: @username или телефон")

@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()

    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data.get('name')}\n"
        f"📲 Контакт: {msg.text}\n"
        f"🆔 ID: <code>{msg.from_user.id}</code>\n"
        f"⌚ {now_str()}"
    )

    if OWNER_ID:
        await bot.send_message(OWNER_ID, text)

    await msg.answer(
        "✅ Спасибо! Я свяжусь с тобой.",
        reply_markup=main_menu()
    )
    await state.clear()

# =========================
# YANDEX GPT
# =========================
async def yandex_gpt(prompt: str) -> str:
    if not YANDEX_API_KEY:
        return "ИИ временно недоступен."

    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {
        "Authorization": f"Api-Key {YANDEX_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "modelUri": YANDEX_MODEL,
        "completionOptions": {"temperature": 0.6, "maxTokens": 300},
        "messages": [{"role": "user", "text": prompt}],
    }

    async with aiohttp.ClientSession() as s:
        async with s.post(url, headers=headers, json=payload) as r:
            data = await r.json()
            return data["result"]["alternatives"][0]["message"]["text"]

@router.callback_query(F.data == "ai_demo")
async def ai_demo(call: CallbackQuery):
    await call.message.answer("Задай любой вопрос про бизнес или ботов.")

@router.message()
async def ai_chat(msg: Message, state: FSMContext):
    if await state.get_state():
        return
    reply = await yandex_gpt(msg.text)
    await msg.answer(reply)

# =========================
# MAIN
# =========================
async def main():
    logging.info("🚀 Bot started")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
