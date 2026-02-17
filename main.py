# ================================
#  BOT MAKER — ПОРТФОЛИО-БОТ (FULL)
#  + SQLite аналитика
#  + Админ-кнопка со статистикой
#  + БЕЗ ИИ
# ================================

import os
import sqlite3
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

# =========================
# ENV
# =========================
load_dotenv()

TOKEN = os.getenv("TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)

if not TOKEN:
    raise RuntimeError("❌ TOKEN не задан в .env")

# =========================
# BOT INIT
# =========================
bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

# =========================
# UTILS
# =========================
def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")

# =========================
# DATABASE (SQLite)
# =========================
DB_PATH = os.path.join(os.path.dirname(__file__), "bot.db")

def get_db():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_db() as conn:
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at TEXT
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event TEXT,
            created_at TEXT
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            contact TEXT,
            created_at TEXT
        )
        """)

        conn.commit()

def register_user(user):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("""
        INSERT OR IGNORE INTO users (user_id, username, first_name, joined_at)
        VALUES (?, ?, ?, ?)
        """, (
            user.id,
            user.username or "",
            user.first_name or "",
            now_str()
        ))
        conn.commit()

def log_event(user_id: int, event: str):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO events (user_id, event, created_at)
        VALUES (?, ?, ?)
        """, (
            user_id,
            event,
            now_str()
        ))
        conn.commit()

def save_lead(user_id: int, name: str, contact: str):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO leads (user_id, name, contact, created_at)
        VALUES (?, ?, ?, ?)
        """, (
            user_id,
            name,
            contact,
            now_str()
        ))
        conn.commit()

def get_stats():
    with get_db() as conn:
        cur = conn.cursor()

        # Уникальные пользователи (кроме тебя)
        users = cur.execute("""
            SELECT COUNT(*)
            FROM users
            WHERE user_id != ?
        """, (OWNER_ID,)).fetchone()[0]

        # Уникальные люди, которые нажали /start (кроме тебя)
        starts = cur.execute("""
            SELECT COUNT(DISTINCT user_id)
            FROM events
            WHERE event = 'start'
              AND user_id != ?
        """, (OWNER_ID,)).fetchone()[0]

        # Уникальные люди, которые нажали "Кейсы"
        cases = cur.execute("""
            SELECT COUNT(DISTINCT user_id)
            FROM events
            WHERE event = 'cases'
              AND user_id != ?
        """, (OWNER_ID,)).fetchone()[0]

        # Уникальные люди, которые начали заявку
        lead_started = cur.execute("""
            SELECT COUNT(DISTINCT user_id)
            FROM events
            WHERE event = 'lead_start'
              AND user_id != ?
        """, (OWNER_ID,)).fetchone()[0]

        # Реальные заявки (кроме тебя)
        leads = cur.execute("""
            SELECT COUNT(*)
            FROM leads
            WHERE user_id != ?
        """, (OWNER_ID,)).fetchone()[0]

        return users, starts, cases, lead_started, leads


# =========================
# FSM
# =========================
class LeadForm(StatesGroup):
    name = State()
    contact = State()

# =========================
# MENUS
# =========================
def main_menu(user_id: int) -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton(text="📂 Примеры работ", callback_data="portfolio")],
        [InlineKeyboardButton(text="📌 Кейсы", callback_data="cases")],
        [InlineKeyboardButton(text="💰 Тарифы", callback_data="prices")],
        [InlineKeyboardButton(text="⭐ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="✍️ Оставить заявку", callback_data="leave_request")],
        [InlineKeyboardButton(text="📍 Где используют ботов", callback_data="use_cases")],
        [InlineKeyboardButton(
            text="🌐 Мой сайт",
            url="https://xolldaveres.github.io/#top"
        )],
    ]

    if user_id == OWNER_ID:
        keyboard.append(
            [InlineKeyboardButton(text="📊 Админ / Статистика", callback_data="admin_stats")]
        )

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_home")]
        ]
    )

# =========================
# INIT DB ON START
# =========================
init_db()
# =========================
# START
# =========================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()

    # analytics
    try:
        register_user(msg.from_user)
        log_event(msg.from_user.id, "start")
    except Exception as e:
        logging.error(f"[ANALYTICS start ERROR] {e}")

    name = msg.from_user.first_name or "друг"
    greet = f"👋 Привет, {name}!\n\n"

    caption = (
        f"{greet}"
        "Я проектирую и внедряю Telegram- и AI-решения для бизнеса.\n\n"
        "Работаю не как разработчик ботов, а как проектный архитектор —\n"
        "беру задачу целиком и отвечаю за то, чтобы система реально работала.\n\n"
        "Чаще всего решаю задачи:\n"
        "— автоматизация заявок и записей\n"
        "— первичная обработка клиентов\n"
        "— консультации и поддержка\n"
        "— снижение нагрузки на команду\n\n"
        "Мой подход:\n"
        "сначала разобраться в процессе и боли бизнеса,\n"
        "потом спроектировать решение и довести его до результата.\n\n"
        "Здесь ты можешь посмотреть кейсы,\n"
        "понять формат работы и решить, подойдёт ли это под твою задачу."
    )

    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await msg.answer_photo(
            FSInputFile(photo_path),
            caption=caption,
            reply_markup=main_menu(msg.from_user.id)
        )
    else:
        await msg.answer(caption, reply_markup=main_menu(msg.from_user.id))



@router.callback_query(F.data == "back_home")
async def back_home(call: CallbackQuery):
    # analytics (optional)
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "back_home")
    except Exception as e:
        logging.error(f"[ANALYTICS back_home ERROR] {e}")

    await call.message.answer(
        "Чем могу помочь сейчас?",
        reply_markup=main_menu(call.from_user.id)
    )

# =========================
# PORTFOLIO
# =========================
@router.callback_query(F.data == "portfolio")
async def portfolio_handler(call: CallbackQuery):
    # analytics
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "portfolio")
    except Exception as e:
        logging.error(f"[ANALYTICS portfolio ERROR] {e}")

    text = (
        "📂 <b>Проекты и реализованные решения</b>\n\n"
        "Ниже — примеры спроектированных решений под конкретные бизнес-задачи.\n\n"

        "<b>Запись и работа с клиентами</b>\n"
        "• @myMassageSoulBot — система записи и услуг без ручной переписки\n"
        "• @DariaHairProBot — автоматизация записи и консультаций для бьюти-ниши\n"
        "• @SofaMasterBot — первичная консультация и приём заявок для студии мебели\n\n"

        "<b>Заявки и клиентские потоки</b>\n"
        "• @myClientFlowBot — сбор заявок с фиксацией данных и источников\n"
        "• SimpleCRMbot — упрощённая CRM-логика под Telegram\n"
        "• @DetailingShowroomBot — квалификация клиентов до общения с менеджером\n\n"

        "<b>ИИ и диалоговые сценарии</b>\n"
        "• @mySoulTarotBot — пример сложной диалоговой логики\n"
        "• @SmartCloser15Bot — бот-ассистент, который объясняет услуги и снимает нагрузку с менеджера\n\n"

        "🌐 <a href='https://xolldaveres.github.io/#top'>Сайт с описанием проектов</a>\n\n"
        "Каждый проект начинается с задачи, а не с шаблона.\n"
        "Если процесс нестандартный — это нормально, с этого и начинается проектирование."
    )

    await call.message.answer(text, reply_markup=back_menu())

# =========================
# CASES
# =========================
@router.callback_query(F.data == "cases")
async def cases_handler(call: CallbackQuery):
    # analytics
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "cases")
    except Exception as e:
        logging.error(f"[ANALYTICS cases ERROR] {e}")

    cases = [
        {
            "caption": (
                "<b>Кейс: Telegram-система записи для частного мастера</b>\n\n"
                "Клиент — частный специалист с регулярным потоком обращений.\n\n"
                "<b>Задачи:</b>\n"
                "— убрать хаос в личных сообщениях\n"
                "— собрать услуги и цены в одном месте\n"
                "— автоматизировать запись клиентов\n\n"
                "<b>Решение:</b>\n"
                "Спроектирована Telegram-система записи:\n"
                "структура услуг, сценарий взаимодействия и передача данных владельцу.\n\n"
                "<b>Результат:</b>\n"
                "Клиент перестал тратить время на переписку,\n"
                "а клиенты стали записываться самостоятельно.\n\n"
                "<b>Формат:</b> проект под ключ."
            ),
            "images": [
                "images/cases/case1_bot.jpg",
                "images/cases/case1_payment.jpg",
                "images/cases/case1_chat.jpg",
            ],
        },
        {
            "caption": (
                "<b>Кейс: Telegram-система для Таро-практика</b>\n\n"
                "Клиент — практикующий специалист.\n"
                "Формат — консультации и дополнительные продукты.\n\n"
                "<b>Задачи:</b>\n"
                "— структурировать услуги и цены\n"
                "— сократить ручную переписку\n"
                "— дать быстрые ответы на частые вопросы\n\n"
                "<b>Решение:</b>\n"
                "Telegram-бот с разделами услуг, инфо-блоками и заявкой.\n"
                "Настроена логика диалога и навигация по сценариям.\n\n"
                "<b>Результат:</b>\n"
                "Клиенты лучше понимают формат работы\n"
                "и приходят более подготовленными.\n\n"
                "<b>Формат:</b> проект под ключ."
            ),
            "images": [
                "images/cases/case2_bot.jpg",
                "images/cases/case2_payment.jpg",
                "images/cases/case2_chat.jpg",
            ],
        },
        {
            "caption": (
                "<b>Кейс: Telegram-система для психолога</b>\n\n"
                "Клиент — практикующий психолог с постоянным потоком обращений.\n\n"
                "<b>Задачи:</b>\n"
                "— создать безопасную и понятную точку входа для клиентов\n"
                "— структурировать услуги и формат работы\n"
                "— снизить нагрузку на личные сообщения\n\n"
                "<b>Решение:</b>\n"
                "Спроектирована Telegram-система как цифровая приёмная:\n"
                "навигация, сценарий первого контакта и аккуратная заявка.\n"
                "Особый акцент — на доверительный тон и отсутствие давления.\n\n"
                "<b>Результат:</b>\n"
                "Клиент получает осознанные обращения,\n"
                "а не поток хаотичных сообщений.\n\n"
                "<b>Формат:</b> проект под ключ."
            ),
            "images": [
                "images/cases/case3_bot.jpg",
                "images/cases/case3_payment.jpg",
                "images/cases/case3_chat.jpg",  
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
        "Если нужен похожий проект — нажми «Оставить заявку».",
        reply_markup=back_menu(),
    )

# =========================
# PRICES
# =========================
@router.callback_query(F.data == "prices")
async def prices_handler(call: CallbackQuery):
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "prices")
    except Exception as e:
        logging.error(f"[ANALYTICS prices ERROR] {e}")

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
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "feedback")
    except Exception as e:
        logging.error(f"[ANALYTICS feedback ERROR] {e}")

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
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "use_cases")
    except Exception as e:
        logging.error(f"[ANALYTICS use_cases ERROR] {e}")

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
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "lead_start")
    except Exception as e:
        logging.error(f"[ANALYTICS lead_start ERROR] {e}")

    await state.set_state(LeadForm.name)
    await call.message.answer(
        "✍️ Как тебя зовут?",
        reply_markup=back_menu()
    )


@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    name = (msg.text or "").strip()
    if not name:
        await msg.answer(
            "Напиши, пожалуйста, имя, чтобы я понимал, как к тебе обращаться."
        )
        return

    await state.update_data(name=name)
    await state.set_state(LeadForm.contact)
    await msg.answer(
        "📲 Оставь удобный контакт: @username или телефон."
    )


@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    contact = (msg.text or "").strip()
    if not contact:
        await msg.answer(
            "Нужен контакт, чтобы я мог ответить. Напиши @username или телефон."
        )
        return

    data = await state.get_data()
    name = data.get("name", "—")

    try:
        save_lead(msg.from_user.id, name, contact)
    except Exception as e:
        logging.error(f"[SAVE LEAD ERROR] {e}")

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
        "Можешь дальше посмотреть примеры работ.",
        reply_markup=main_menu(msg.from_user.id),
    )
    await state.clear()


# =========================
# ADMIN STATS
# =========================
@router.callback_query(F.data == "admin_stats")
async def admin_stats(call: CallbackQuery):
    if call.from_user.id != OWNER_ID:
        return

    users, starts, cases, lead_started, leads = get_stats()

    text = (
        "📊 <b>Статистика бота</b>\n\n"
        f"👤 Пользователей: {users}\n"
        f"🚪 Зашли: {starts}\n"
        f"📌 Кейсы: {cases}\n"
        f"✍️ Начали заявку: {lead_started}\n"
        f"✅ Заявок: {leads}"
    )

    await call.message.answer(text, reply_markup=back_menu())


# =========================
# MAIN
# =========================
async def main():
    logging.info("🚀 SmartCloserBot запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
