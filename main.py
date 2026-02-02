# ================================
#  BOT MAKER — ПОРТФОЛИО-БОТ (FULL)
#  Примеры работ, тарифы, заявка, ИИ-демо
#  + КЕЙСЫ (альбомом: 3 фото в связке + текст)
#  + ОТЗЫВЫ (картинками)
#
#  OpenAI -> YandexGPT
#  Google Sheets -> OPTIONAL (если настроено, пишем туда; иначе в файл + админу)
#  Один файл main.py (MVP-friendly)
# ================================

import os
import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any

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

# Yandex GPT
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY", "").strip()
YANDEX_MODEL = os.getenv("YANDEX_MODEL", "gpt://b1gv7cakhjte8jqbjhv1/yandexgpt/rc").strip()
YANDEX_TIMEOUT_SEC = int(os.getenv("YANDEX_TIMEOUT_SEC", "30") or 30)

# Google Sheets (optional)
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL", "").strip()
GOOGLE_CREDS_FILE = os.getenv("GOOGLE_CREDS_FILE", "").strip()  # recommended
CREDENTIALS_JSON = os.getenv("CREDENTIALS_JSON", "").strip()    # can be JSON string OR path (we support both now)

# Persistent FSM (recommended)
REDIS_DSN = os.getenv("REDIS_DSN", "").strip()

if not TOKEN:
    raise RuntimeError("❌ TOKEN не задан в .env")

# =========================
# LOGGING
# =========================
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _project_dir() -> str:
    return os.path.dirname(__file__)


def _append_jsonl(filename: str, item: Dict[str, Any]) -> None:
    """
    Safe append JSONL рядом с main.py
    """
    try:
        path = os.path.join(_project_dir(), filename)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    except Exception as e:
        logging.error(f"[JSONL APPEND ERROR] file={filename} err={e}")


def remember_user(user: Optional[Any], source: str = "bot") -> None:
    """
    Простая "память": фиксируем пользователя в users.jsonl
    (для аналитики / учёта / будущей сегментации).
    """
    try:
        if not user:
            return
        item = {
            "id": str(user.id),
            "username": (user.username or "").strip(),
            "first_name": (user.first_name or "").strip(),
            "last_name": (user.last_name or "").strip(),
            "language_code": (user.language_code or "").strip(),
            "created_at": now_str(),
            "source": source,
        }
        _append_jsonl("users.jsonl", item)
    except Exception as e:
        logging.error(f"[REMEMBER_USER ERROR] {e}")


# =========================
# BOT INIT (FSM STORAGE)
# =========================
def build_storage():
    """
    Если задан REDIS_DSN -> RedisStorage (память не слетает при рестартах)
    Иначе -> MemoryStorage (как раньше).
    """
    if not REDIS_DSN:
        logging.warning("FSM Storage: MemoryStorage (state will reset on restart). Set REDIS_DSN for production.")
        return MemoryStorage()

    try:
        from aiogram.fsm.storage.redis import RedisStorage
        from redis.asyncio import Redis

        redis = Redis.from_url(REDIS_DSN, encoding="utf-8", decode_responses=True)
        logging.info("FSM Storage: RedisStorage enabled ✅")
        return RedisStorage(redis=redis)
    except Exception as e:
        logging.error(f"FSM Storage: failed to init RedisStorage -> fallback MemoryStorage. Error: {e}")
        return MemoryStorage()


bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=build_storage())
router = Router()
dp.include_router(router)

# =========================
# OPTIONAL: GOOGLE SHEETS SETUP
# =========================
LEADS_HEADERS = ["id", "name", "contact", "created_at", "source"]
SHEETS_ENABLED = False
_ws_leads = None


def _read_creds_dict() -> Optional[Dict[str, Any]]:
    """
    Поддержка:
    - GOOGLE_CREDS_FILE (путь) — рекомендовано
    - CREDENTIALS_JSON:
        a) реальный JSON (строка)
        b) путь к json-файлу (как у тебя сейчас) ✅
    """
    # 1) preferred: creds file
    if GOOGLE_CREDS_FILE:
        try:
            if os.path.exists(GOOGLE_CREDS_FILE):
                with open(GOOGLE_CREDS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            logging.warning(f"Google Sheets: creds file not found: {GOOGLE_CREDS_FILE}")
        except Exception as e:
            logging.warning(f"Google Sheets: failed reading creds file: {e}")

    # 2) CREDENTIALS_JSON: can be JSON string or file path
    if CREDENTIALS_JSON:
        # if it's a path to file
        try:
            if os.path.exists(CREDENTIALS_JSON):
                with open(CREDENTIALS_JSON, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logging.warning(f"Google Sheets: failed reading CREDENTIALS_JSON as file path: {e}")

        # else treat as json string
        try:
            return json.loads(CREDENTIALS_JSON)
        except Exception as e:
            logging.warning(f"Google Sheets: invalid CREDENTIALS_JSON (not json, not file): {e}")

    return None


def _try_init_google_sheets():
    """
    Не падаем, даже если Google не настроен или библиотеки не стоят.
    """
    global SHEETS_ENABLED, _ws_leads

    if not GOOGLE_SHEET_URL:
        logging.info("Google Sheets: GOOGLE_SHEET_URL not set -> disabled")
        return

    creds_dict = _read_creds_dict()
    if creds_dict is None:
        logging.info("Google Sheets: no credentials provided -> disabled")
        return

    try:
        import gspread
        from gspread.exceptions import WorksheetNotFound

        gc = gspread.service_account_from_dict(creds_dict)
        sheet = gc.open_by_url(GOOGLE_SHEET_URL)

        try:
            ws = sheet.worksheet("Заявки")
        except WorksheetNotFound:
            ws = sheet.add_worksheet(title="Заявки", rows=1000, cols=max(10, len(LEADS_HEADERS)))
            ws.append_row(LEADS_HEADERS)

        # ensure headers
        headers = ws.row_values(1)
        if not headers:
            ws.update("A1", [LEADS_HEADERS])
            headers = LEADS_HEADERS
        else:
            missing = [h for h in LEADS_HEADERS if h not in headers]
            if missing:
                ws.update("A1", [headers + missing])

        _ws_leads = ws
        SHEETS_ENABLED = True
        logging.info("Google Sheets: enabled ✅")
    except Exception as e:
        logging.warning(f"Google Sheets: init failed -> disabled. Error: {e}")
        SHEETS_ENABLED = False
        _ws_leads = None


_try_init_google_sheets()


def save_lead_local(user_id: int, name: str, contact: str, source: str = "bot"):
    """
    Всегда работает. Пишем в файл рядом с main.py: leads.jsonl
    """
    try:
        item = {
            "id": str(user_id),
            "name": name,
            "contact": contact,
            "created_at": now_str(),
            "source": source,
        }
        _append_jsonl("leads.jsonl", item)
    except Exception as e:
        logging.error(f"[SAVE_LEAD_LOCAL ERROR] {e}")


def save_lead(user_id: int, name: str, contact: str, source: str = "bot"):
    """
    Если Google включен — пишем туда.
    Если нет — пишем локально.
    """
    if SHEETS_ENABLED and _ws_leads is not None:
        try:
            headers = _ws_leads.row_values(1)
            if not headers:
                headers = LEADS_HEADERS
                _ws_leads.update("A1", [LEADS_HEADERS])

            row = [""] * len(headers)

            def idx(col_name: str) -> int:
                return headers.index(col_name)

            if "id" in headers:
                row[idx("id")] = str(user_id)
            if "name" in headers:
                row[idx("name")] = name
            if "contact" in headers:
                row[idx("contact")] = contact
            if "created_at" in headers:
                row[idx("created_at")] = now_str()
            if "source" in headers:
                row[idx("source")] = source

            _ws_leads.append_row(row)
            return
        except Exception as e:
            logging.error(f"[SAVE_LEAD_SHEETS ERROR] {e}")

    # fallback
    save_lead_local(user_id, name, contact, source)


# =========================
# FSM
# =========================
class LeadForm(StatesGroup):
    name = State()
    contact = State()


# =========================
# MENUS
# =========================
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
            [InlineKeyboardButton(text="📌 Кейсы", callback_data="cases")],
            [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
            [InlineKeyboardButton(text="⭐ Отзывы", callback_data="feedback")],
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


# =========================
# START + NAV
# =========================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()

    remember_user(msg.from_user, source="start")

    name = msg.from_user.first_name or "друг"
    greet = f"👋 Привет, {name}!\n\n"

    caption = (
        f"{greet}"
        "Я проектирую Telegram-решения для бизнеса.\n\n"
        "Помогаю навести порядок в заявках, записи и общении с клиентами.\n"
        "Боты берут на себя рутину: отвечают, принимают обращения, ведут клиента по сценарию.\n\n"
        "Я не продаю шаблоны — сначала разбираюсь в задаче, потом предлагаю решение.\n"
        "Здесь можно посмотреть примеры проектов, кейсы и формат работы.\n\n"
        "Если хочешь понять, подойдёт ли бот под твою задачу — можно обсудить."
    )

    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await msg.answer_photo(
            FSInputFile(photo_path),
            caption=caption,
            reply_markup=main_menu()
        )
    else:
        await msg.answer(caption, reply_markup=main_menu())


@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    await call.message.answer("Чем могу помочь сейчас?", reply_markup=main_menu())


# =========================
# PORTFOLIO
# =========================
@router.callback_query(F.data == "portfolio")
async def portfolio_handler(call: CallbackQuery):
    text = (
        "📂 <b>Примеры реализованных проектов</b>\n\n"
        "<b>Запись и работа с клиентами</b>\n"
        "• @myMassageSoulBot — онлайн-запись и услуги без переписки\n"
        "• @DariaHairProBot — автоматизация записи для бьюти-мастера\n"
        "• @SofaMasterBot — консультации и приём заявок для студии мебели\n\n"
        "<b>Заявки и обработка обращений</b>\n"
        "• @myClientFlowBot — сбор заявок с фиксацией данных и источников\n"
        "• SimpleCRMbot — упрощённая система работы с клиентами\n"
        "• @DetailingShowroomBot — заявки и первичная квалификация клиентов\n\n"
        "<b>ИИ-ассистенты и диалоговые сценарии</b>\n"
        "• @mySoulTarotBot — демонстрация логики общения и сценариев\n"
        "• @SmartCloser15Bot — бот, который объясняет услуги и отвечает за менеджера\n\n"
        "<b>Подход и детали:</b>\n"
        "🌐 <a href='https://xolldaveres.github.io/#top'>Сайт с примерами проектов</a>\n\n"
        "Каждый проект — под конкретную задачу.\n"
        "Если бизнес-процесс нестандартный — это нормально."
    )

    await call.message.answer(text, reply_markup=back_menu())


# =========================
# CASES (MEDIA GROUP)
# =========================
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
                "Клиент — Таро-практик.\n"
                "Формат — консультации и дополнительные продукты (курсы/пакеты).\n\n"
                "<b>Задача:</b>\n"
                "— показать услуги и цены в понятном меню\n"
                "— записывать клиентов без лишней переписки\n"
                "— давать быстрые ответы на частые вопросы\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с разделами услуг, инфо-блоками и заявкой.\n"
                "Плюс ИИ-ассистент для диалогов и обработки типовых вопросов.\n\n"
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


# =========================
# PRICES
# =========================
@router.callback_query(F.data == "prices")
async def prices_handler(call: CallbackQuery):
    text = (
        "💼 <b>Формат работы</b>\n\n"
        "<b>Базовые решения</b>\n"
        "Подходят для понятных задач: заявки, запись, структура услуг.\n"
        "Минимум лишнего — бот делает конкретную функцию.\n\n"
        "<b>Проектные решения</b>\n"
        "Когда важно выстроить логику, сценарии и контроль процессов.\n"
        "Проектирование, тестирование и доработка под реальное использование.\n\n"
        "<b>ИИ-ассистенты</b>\n"
        "Telegram как точка общения с клиентами: ответы, навигация, первичный контакт.\n"
        "Сценарии настраиваются под бизнес, а не «как у всех».\n\n"
        "Стоимость зависит от задачи и объёма работ.\n"
        "Сначала обсуждаем цель — потом предлагаем решение."
    )

    await call.message.answer(text, reply_markup=back_menu())


# =========================
# FEEDBACK (IMAGES)
# =========================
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


# =========================
# USE CASES
# =========================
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
        "Если хочешь автоматизировать часть рутины — предложу вариант под твою нишу."
    )
    await call.message.answer(text, reply_markup=back_menu())


# =========================
# LEAD FORM
# =========================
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

    remember_user(msg.from_user, source="lead_form")

    # save lead (sheets if enabled, otherwise local file)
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
        "✅ Спасибо! Заявка сохранена. Я свяжусь с тобой по указанному контакту.\n\n"
        "Можешь дальше посмотреть примеры работ или пообщаться с ИИ-ботом.",
        reply_markup=main_menu(),
    )
    await state.clear()


# =========================
# YANDEX GPT (AI CORE)
# =========================
async def yandex_gpt_request(prompt: str) -> str:
    if not YANDEX_API_KEY:
        return "⚠️ ИИ временно недоступен (нет ключа)."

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
            "maxTokens": 320,
        },
        "messages": [
            {
                "role": "system",
                "text": (
                    "Ты деловой Telegram-ассистент.\n"
                    "Отвечай кратко (2–4 предложения).\n"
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

    timeout = aiohttp.ClientTimeout(total=YANDEX_TIMEOUT_SEC)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
            ) as resp:
                if resp.status != 200:
                    body = ""
                    try:
                        body = await resp.text()
                    except Exception:
                        pass
                    logging.error(f"[YANDEX GPT HTTP {resp.status}] {body[:300]}")
                    return "⚠️ ИИ сейчас недоступен. Попробуй позже."

                data = await resp.json()
                return data["result"]["alternatives"][0]["message"]["text"].strip()
    except asyncio.TimeoutError:
        logging.error("[YANDEX GPT TIMEOUT]")
        return "⚠️ ИИ не ответил вовремя. Попробуй ещё раз."
    except Exception as e:
        logging.error(f"[YANDEX GPT ERROR] {e}")
        return "⚠️ Ошибка при работе с ИИ."


# =========================
# AI DEMO ENTRY
# =========================
@router.callback_query(F.data == "ai_demo")
async def ai_demo_info(call: CallbackQuery):
    await call.message.answer(
        "🤖 <b>Демо ИИ-ассистента</b>\n\n"
        "Напиши любой вопрос про бизнес, клиентов или Telegram-ботов.\n"
        "Я отвечу в формате делового ассистента.",
        reply_markup=back_menu(),
    )


# =========================
# AI FREE CHAT
# =========================
@router.message()
async def ai_free_chat(msg: Message, state: FSMContext):
    # если пользователь в форме — не мешаем
    if await state.get_state() is not None:
        return

    remember_user(msg.from_user, source="message")

    text = (msg.text or "").strip()
    if not text:
        return

    reply = await yandex_gpt_request(text)
    await msg.answer(reply)


# =========================
# RESET
# =========================
@router.message(Command("reset"))
async def reset_handler(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("🔄 Сессию сбросил. Можно начать заново — /start")


# =========================
# MAIN
# =========================
async def main():
    logging.info("🚀 SmartCloserBot запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
