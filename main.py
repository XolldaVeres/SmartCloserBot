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

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID") or 0)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON")

if not all([TOKEN, OWNER_ID, OPENAI_API_KEY, GOOGLE_SHEET_URL, CREDENTIALS_JSON]):
    raise ValueError("❗ Заполни .env")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

client_ai = OpenAI(api_key=OPENAI_API_KEY)
gc = gspread.service_account_from_dict(json.loads(CREDENTIALS_JSON))
sheet = gc.open_by_url(GOOGLE_SHEET_URL)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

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
        ws.update("A1", [headers + missing])
    return ws

ws_leads = get_or_create_leads_ws()

def save_lead(user_id, name, contact, source="bot"):
    headers = ws_leads.row_values(1)
    row = [""] * len(headers)
    row[headers.index("id")] = str(user_id)
    row[headers.index("name")] = name
    row[headers.index("contact")] = contact
    row[headers.index("created_at")] = now_str()
    if "source" in headers:
        row[headers.index("source")] = source
    ws_leads.append_row(row)

class LeadForm(StatesGroup):
    name = State()
    contact = State()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
        [InlineKeyboardButton(text="📌 Кейсы", callback_data="cases")],
        [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
        [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="🤖 Демо ИИ-бота", callback_data="ai_demo")],
        [InlineKeyboardButton(text="📍 Где используют ботов", callback_data="use_cases")],
        [InlineKeyboardButton(text="🌐 Мой сайт", url="https://xolldaveres.github.io/#top")]
    ])

def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_home")]
    ])

@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    caption = (
        f"👋 Привет, {msg.from_user.first_name or 'друг'}!\n\n"
        "Это мой портфолио-бот по Telegram-автоматизации.\n"
        "Здесь можно посмотреть примеры ботов, кейсы, тарифы и оставить заявку."
    )
    if os.path.exists("images/photo1.jpg"):
        await msg.answer_photo(FSInputFile("images/photo1.jpg"), caption=caption, reply_markup=main_menu())
    else:
        await msg.answer(caption, reply_markup=main_menu())

@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Чем могу помочь сейчас?", reply_markup=main_menu())

@router.callback_query(F.data == "portfolio")
async def portfolio_handler(call: CallbackQuery):
    text = (
        "📂 <b>Примеры моих ботов</b>\n\n"
        "<b>Боты для записи и расписаний:</b>\n"
        "• @myMassageSoulBot — запись на массаж, расписание, прайс\n"
        "• @DariaHairProBot — онлайн-запись к бьюти-мастеру\n"
        "• @SofaMasterBot — запись и консультации для мебельной студии\n\n"
        "<b>Боты для заявок + Google-таблицы:</b>\n"
        "• @myClientFlowBot — приём заявок с сохранением в таблицу\n"
        "• SimpleCRMbot — мини-CRM для заявок и клиентов\n"
        "• @DetailingShowroomBot — заявки для детейлинг-центра\n\n"
        "<b>ИИ-боты и ассистенты:</b>\n"
        "• @mySoulTarotBot — Таро-ассистент с ИИ и памятью\n"
        "• @SmartCloser15Bot — Telegram-ассистент для презентации услуг\n\n"
        "<b>Полное портфолио:</b>\n"
        "🌐 <a href='https://xolldaveres.github.io/#top'>Сайт с примерами работ</a>"
    )
    await call.message.answer(text, reply_markup=back_menu())

@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    cases = [
        {
            "caption": (
                "<b>Кейс: Telegram-бот для частного мастера (массаж)</b>\n\n"
                "Клиент — частный мастер.\n\n"
                "<b>Задача:</b>\n"
                "— упростить запись клиентов\n"
                "— собрать услуги и цены\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с меню, записью и админ-панелью.\n\n"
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
                "Клиент — частный Таро-практик.\n\n"
                "<b>Задача:</b>\n"
                "— оформить услуги и курсы\n"
                "— добавить ИИ-ассистента\n"
                "— упростить запись клиентов\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с меню услуг, ИИ-ответами, записью и курсами.\n\n"
                "<b>Срок:</b> 2–3 дня."
            ),
            "images": [
                "images/cases/case2_bot.jpg",
                "images/cases/case2_payment.jpg",
                "images/cases/case2_chat.jpg",
            ],
        },
    ]

    any_sent = False
    for case in cases:
        album = MediaGroupBuilder(caption=case["caption"])
        added = 0
        for img in case["images"]:
            if os.path.exists(img):
                album.add_photo(FSInputFile(img))
                added += 1
        if added:
            any_sent = True
            await call.message.answer_media_group(album.build())

    if any_sent:
        await call.message.answer(
            "Если нужен похожий бот — нажми «Оставить заявку».",
            reply_markup=back_menu(),
        )
    else:
        await call.message.answer(
            "Кейсы не загружены. Добавь изображения.",
            reply_markup=back_menu(),
        )

@router.callback_query(F.data == "prices")
async def prices_handler(call: CallbackQuery):
    text = (
        "💰 <b>Тарифы</b>\n\n"
        "🟢 <b>Простой бот — от 1 500 ₽</b>\n"
        "• Меню, кнопки, базовая структура\n"
        "• Подходит для визитки, инфо-бота\n\n"
        "🔵 <b>Бот для заявок — от 4 000 ₽</b>\n"
        "• Заявка через бота\n"
        "• Сохранение в Google-таблицу\n"
        "• Уведомление администратора\n\n"
        "🟠 <b>Премиум-логика — от 8 000 ₽</b>\n"
        "• Статусы, улучшенная логика, напоминания\n"
        "• Удобная таблица для работы с клиентами\n\n"
        "🟣 <b>ИИ-бот / ассистент — от 10 000 ₽</b>\n"
        "• GPT-ассистент под нишу\n"
        "• Сценарии диалога, обработка частых вопросов\n\n"
        "Если бюджет небольшой — можно подобрать решения под задачу.\n"
        "Просто напиши или нажми «Оставить заявку»."
    )
    await call.message.answer(text, reply_markup=back_menu())


@router.callback_query(F.data == "use_cases")
async def use_cases_handler(call: CallbackQuery):
    await call.message.answer("📍 Используют в услугах, салонах, курсах.", reply_markup=back_menu())

@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await call.message.answer("Как тебя зовут?", reply_markup=back_menu())

@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await state.set_state(LeadForm.contact)
    await msg.answer("Оставь контакт.")

@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    save_lead(msg.from_user.id, data["name"], msg.text.strip())
    await msg.answer("Заявка принята.", reply_markup=main_menu())
    await state.clear()

@router.callback_query(F.data == "ai_demo")
async def ai_demo_info(call: CallbackQuery):
    await call.message.answer("Напиши вопрос — отвечу как ИИ-ассистент.", reply_markup=back_menu())

@router.message()
async def ai_free_chat(msg: Message, state: FSMContext):
    if await state.get_state() is not None:
        return
    r = client_ai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Деловой ассистент."},
            {"role": "user", "content": msg.text},
        ],
    )
    await msg.answer(r.choices[0].message.content)

async def main():
    logging.info("🚀 BotMaker портфолио-бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    asyncio.run(main())
