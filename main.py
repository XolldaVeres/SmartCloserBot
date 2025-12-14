# ================================
#  BOT MAKER — ПОРТФОЛИО-БОТ
#  Примеры работ, тарифы, заявка, ИИ-демо
#  + КЕЙСЫ (альбомом: 3 фото в связке + текст)
# ================================

import os
import json
import asyncio
import logging
from datetime import datetime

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
    raise ValueError(
        "❗ Заполни .env: TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON"
    )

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

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# -------------------------
#   SHEET: ЗАЯВКИ
# -------------------------
LEADS_HEADERS = ["id", "name", "contact", "created_at", "source"]


def get_or_create_leads_ws():
    try:
        ws = sheet.worksheet("Заявки")
    except WorksheetNotFound:
        ws = sheet.add_worksheet(title="Заявки", rows=1000, cols=len(LEADS_HEADERS))
        ws.append_row(LEADS_HEADERS)
        return ws

    headers = ws.row_values(1)
    if not headers:
        ws.update("A1", [LEADS_HEADERS])
        return ws

    missing = [h for h in LEADS_HEADERS if h not in headers]
    if missing:
        headers = headers + missing
        ws.update("A1", [headers])
    return ws


ws_leads = get_or_create_leads_ws()


def save_lead(user_id: int, name: str, contact: str, source: str = "bot"):
    try:
        headers = ws_leads.row_values(1)
        row = [""] * len(headers)

        def idx(col_name: str) -> int:
            return headers.index(col_name)

        row[idx("id")] = str(user_id)
        row[idx("name")] = name
        row[idx("contact")] = contact
        row[idx("created_at")] = now_str()
        if "source" in headers:
            row[idx("source")] = source

        ws_leads.append_row(row)
    except Exception as e:
        logging.error(f"[SAVE_LEAD ERROR] {e}")


# -------------------------
#   FSM
# -------------------------
class LeadForm(StatesGroup):
    name = State()
    contact = State()


# -------------------------
#   KEYBOARDS
# -------------------------
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
            [InlineKeyboardButton(text="📌 Кейсы", callback_data="cases")],
            [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
            [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
            [InlineKeyboardButton(text="🤖 Демо ИИ-бота", callback_data="ai_demo")],
            [InlineKeyboardButton(text="📍 Где используют ботов", callback_data="use_cases")],
            [InlineKeyboardButton(text="🌐 Мой сайт", url="https://xolldaveres.github.io/#top")],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_home")]]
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
        "Здесь можно посмотреть примеры ботов, кейсы и оставить заявку.\n"
    )

    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await msg.answer_photo(FSInputFile(photo_path), caption=caption, reply_markup=main_menu())
    else:
        await msg.answer(caption, reply_markup=main_menu())


@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Чем могу помочь сейчас?", reply_markup=main_menu())


# -------------------------
#   КЕЙСЫ (2 КЕЙСА)
# -------------------------
@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    cases = [
        {
            "caption": (
                "<b>Кейс: Telegram-бот для частного мастера (массаж)</b>\n\n"
                "Клиент — частный мастер.\n"
                "Договорённость — при личной встрече.\n\n"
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
        },
        {
            "caption": (
                "<b>Кейс: Telegram-бот для Таро-практика</b>\n\n"
                "Клиент — частный Таро-мастер.\n"
                "Формат — онлайн-консультации.\n\n"
                "<b>Задача:</b>\n"
                "— автоматизировать запись клиентов\n"
                "— структурировать услуги и курсы\n"
                "— снизить нагрузку на личные сообщения\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с ИИ-ассистентом, записью по времени,\n"
                "памятью клиентов и интеграцией с Google-таблицами.\n\n"
                "<b>Срок:</b> 2–3 дня."
            ),
            "images": [
                "images/cases/case2_bot.jpg",
                "images/cases/case2_payment.jpg",
                "images/cases/case2_chat.jpg",
            ],
        },
    ]

    sent = False

    for case in cases:
        album = MediaGroupBuilder(caption=case["caption"])
        added = 0
        for img in case["images"]:
            if os.path.exists(img):
                album.add_photo(FSInputFile(img))
                added += 1
        if added:
            sent = True
            await call.message.answer_media_group(album.build())

    if not sent:
        await call.message.answer(
            "Кейсы ещё не загружены. Добавь изображения в папку images/cases.",
            reply_markup=back_menu(),
        )
        return

    await call.message.answer(
        "Если нужен похожий бот — нажми «Оставить заявку».",
        reply_markup=back_menu(),
    )


# -------------------------
#   LAUNCH
# -------------------------
async def main():
    logging.info("🚀 BotMaker портфолио-бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
