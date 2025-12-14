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
    """Лист 'Заявки' — если нет, создаём."""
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
#   FSM: ЗАЯВКА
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
    greet = f"👋 Привет, {name}!\n\n"

    caption = (
        f"{greet}"
        "Это мой портфолио-бот по Telegram-автоматизации.\n"
        "Здесь можно посмотреть примеры ботов, кейсы, тарифы и оставить заявку.\n\n"
        "Если хочешь, сразу жми «Оставить заявку» — соберу бота под твою задачу.\n"
    )

    photo_path = "images/photo1.jpg"  # логотип/обложка
    if os.path.exists(photo_path):
        await msg.answer_photo(FSInputFile(photo_path), caption=caption, reply_markup=main_menu())
    else:
        await msg.answer(caption, reply_markup=main_menu())


@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Чем могу помочь сейчас?", reply_markup=main_menu())


# -------------------------
#   ПОРТФОЛИО
# -------------------------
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
        "🌐 <a href='https://xolldaveres.github.io/#top'>Сайт с примерами работ</a>\n\n"
        "Если нужно — сделаю бота под твою нишу с нуля.\n"
        "Можно просто нажать «Оставить заявку»."
    )
    await call.message.answer(text, reply_markup=back_menu())


# -------------------------
#   КЕЙСЫ (1 кейс = 1 альбом из 3 фото + текст)
# -------------------------
@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    # Папка для кейсов
    # images/cases/case1_bot.jpg
    # images/cases/case1_payment.jpg
    # images/cases/case1_chat.jpg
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

        # ✅ можешь включить второй кейс когда будут фото:
        # {
        #     "caption": (
        #         "<b>Кейс: Telegram-бот под консультационные услуги</b>\n\n"
        #         "Задача — структурировать услуги и упростить общение.\n"
        #         "Решение — бот с кнопками услуг, инфо-блоками и заявкой.\n"
        #         "Функционал расширяется под задачу клиента."
        #     ),
        #     "images": [
        #         "images/cases/case2_bot.jpg",
        #         "images/cases/case2_payment.jpg",
        #         "images/cases/case2_chat.jpg",
        #     ],
        # },
    ]

    any_sent = False

    for case in cases:
        album = MediaGroupBuilder(caption=case["caption"])
        added = 0
        for img in case["images"]:
            if os.path.exists(img):
                album.add_photo(FSInputFile(img))
                added += 1

        # отправляем только если есть хотя бы 1 картинка
        if added > 0:
            any_sent = True
            await call.message.answer_media_group(album.build())

    if not any_sent:
        await call.message.answer(
            "Пока кейсы не загружены. Добавь фото в папку images/cases и попробуй снова.",
            reply_markup=back_menu(),
        )
        return

    await call.message.answer(
        "Если нужен похожий бот — нажми «Оставить заявку».",
        reply_markup=back_menu(),
    )


# -------------------------
#   ТАРИФЫ (ТВОИ, НЕ МЕНЯЮ!)
# -------------------------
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


# -------------------------
#   (ОПЦИОНАЛЬНО) СТАРЫЕ ОТЗЫВЫ КАРТИНКАМИ
#   Я НЕ УДАЛЯЮ — просто в меню теперь "Кейсы".
#   Если захочешь вернуть — добавим кнопку обратно.
# -------------------------
@router.callback_query(F.data == "feedback")
async def feedback_handler(call: CallbackQuery):
    folder = "images/reviews"
    if not os.path.isdir(folder):
        await call.message.answer(
            "Пока здесь нет отзывов в картинках, но текстовые могу прислать вручную.",
            reply_markup=back_menu(),
        )
        return

    files = sorted(os.listdir(folder))
    sent_any = False

    for filename in files:
        path = os.path.join(folder, filename)
        if os.path.isfile(path):
            sent_any = True
            await call.message.answer_photo(
                FSInputFile(path),
                caption="Отзыв клиента",
            )

    if sent_any:
        await call.message.answer(
            "Если хочешь похожий результат — можно оставить заявку прямо здесь.",
            reply_markup=back_menu(),
        )
    else:
        await call.message.answer(
            "Пока здесь нет отзывов, но скоро появятся.",
            reply_markup=back_menu(),
        )


# -------------------------
#   ГДЕ ИСПОЛЬЗУЮТ
# -------------------------
@router.callback_query(F.data == "use_cases")
async def use_cases_handler(call: CallbackQuery):
    text = (
        "📍 <b>Где используют Telegram-ботов:</b>\n\n"
        "• Салоны красоты\n"
        "• Массаж, SPA, стоматология\n"
        "• Автосервисы, детейлинг\n"
        "• Онлайн-школы и курсы\n"
        "• Небольшие студии и мастерские\n"
        "• Услуги мастеров (ремонт, дизайн, консультации)\n\n"
        "<b>Зачем:</b>\n"
        "— заявки 24/7\n"
        "— меньше ручных ответов\n"
        "— аккуратная база клиентов\n"
        "— больше доверия к проекту\n\n"
        "Если хочешь автоматизировать часть рутины — могу предложить вариант под твою нишу."
    )
    await call.message.answer(text, reply_markup=back_menu())


# -------------------------
#   ЗАЯВКА (FSM)
# -------------------------
@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.set_state(LeadForm.name)
    await call.message.answer("✍️ Как тебя зовут?", reply_markup=back_menu())


@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    name = (msg.text or "").strip()
    if not name:
        await msg.answer("Напиши, пожалуйста, имя, чтобы я понимал, как к тебе обращаться.")
        return

    await state.update_data(name=name)
    await state.set_state(LeadForm.contact)
    await msg.answer("📲 Оставь удобный контакт: @username или телефон.")


@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    contact = (msg.text or "").strip()
    if not contact:
        await msg.answer("Нужен контакт, чтобы я мог ответить. Напиши @username или телефон.")
        return

    data = await state.get_data()
    name = data.get("name", "—")

    save_lead(msg.from_user.id, name, contact, source="bot")

    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {name}\n"
        f"📲 Контакт: {contact}\n"
        f"🆔 User ID: <code>{msg.from_user.id}</code>\n"
        f"⌚ Время: {now_str()}"
    )
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, text)
    except Exception as e:
        logging.error(f"[OWNER_NOTIFY ERROR] {e}")

    await msg.answer(
        "✅ Спасибо! Заявка сохранена. "
        "Я свяжусь с тобой по указанному контакту.\n\n"
        "Можешь дальше посмотреть примеры работ или пообщаться с ИИ-ботом.",
        reply_markup=main_menu(),
    )
    await state.clear()


# -------------------------
#   ДЕМО ИИ-БОТА
# -------------------------
def ai_system_prompt() -> dict:
    return {
        "role": "system",
        "content": (
            "Ты — деловой Telegram-ассистент по автоматизации.\n\n"
            "Стиль: коротко, понятно, по делу. 2–4 предложения. Без воды, без флирта, без лишних эмоций.\n"
            "Объясняй, какие процессы можно автоматизировать ботом, предлагай варианты решений.\n"
            "Если вопрос не про бизнес и не про ботов — отвечай вежливо, но кратко.\n"
            "Ты демонстрационный ИИ-бот, который показывает, как может звучать реальный ассистент для компании."
        ),
    }


@router.callback_query(F.data == "ai_demo")
async def ai_demo_info(call: CallbackQuery):
    text = (
        "🤖 <b>Демо ИИ-бота</b>\n\n"
        "Просто напиши сюда любой вопрос по своему бизнесу, процессам или идее — "
        "я отвечу в формате делового ИИ-ассистента.\n\n"
        "Например:\n"
        "• «Какой бот подойдёт для салона красоты?»\n"
        "• «Как собрать заявки с сайта через Telegram?»\n"
        "• «Как бот может помочь не терять клиентов?»"
    )
    await call.message.answer(text, reply_markup=back_menu())


@router.message()
async def ai_free_chat(msg: Message, state: FSMContext):
    """
    Любое свободное сообщение (когда нет активной формы заявки) — в демо-ИИ.
    """
    current_state = await state.get_state()
    if current_state is not None:
        return

    user_text = msg.text or ""
    if not user_text.strip():
        return

    messages = [
        ai_system_prompt(),
        {"role": "user", "content": user_text},
    ]

    try:
        r = client_ai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.6,
            top_p=0.9,
        )
        reply = (r.choices[0].message.content or "").strip()
    except Exception as e:
        logging.error(f"[OPENAI ERROR] {e}")
        reply = "⚠️ Сейчас не получается получить ответ от модели. Попробуй ещё раз чуть позже."

    await msg.answer(reply)


# -------------------------
#   /RESET (на всякий)
# -------------------------
@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Сессию обнулили. Можно начать заново — /start")


# -------------------------
#   LAUNCH
# -------------------------
async def main():
    logging.info("🚀 BotMaker портфолио-бот запускается…")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
