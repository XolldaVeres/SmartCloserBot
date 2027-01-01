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
import re
from contextlib import closing
from datetime import datetime
from html import escape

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
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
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

# Resolve the FSM step under a per-conversation lock before selecting a handler.
dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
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
    with closing(get_db()) as conn, conn:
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
        # A trigger can silently skip, remove or change the inserted row.
        # Check inside the transaction. The caller only gets a result after COMMIT.
        if cur.rowcount != 1 or conn.execute(
            "SELECT user_id, name, contact FROM leads WHERE id = ?", (cur.lastrowid,)
        ).fetchone() != (user_id, name, contact):
            raise sqlite3.IntegrityError("Lead was not persisted as submitted")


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

    try:
        register_user(msg.from_user)
        log_event(msg.from_user.id, "start")
    except Exception as e:
        logging.error(f"[ANALYTICS start ERROR] {e}")

    name = msg.from_user.first_name or "друг"
    greet = f"👋 Привет, {name}!\n\n"

    caption = (
        f"{greet}"
        "Я разрабатываю Telegram-ботов и AI-ассистентов, которые автоматизируют работу бизнеса и упрощают взаимодействие с клиентами.\n\n"

        "Моя задача — не просто написать бота, а спроектировать полноценную систему:\n"
        "понять логику бизнеса, выстроить сценарии взаимодействия и внедрить решение,\n"
        "которое реально разгружает команду и систематизирует поток клиентов.\n\n"

        "<b>Чаще всего я автоматизирую:</b>\n"
        "• приём заявок и обработку лидов\n"
        "• запись и первичную консультацию клиентов\n"
        "• навигацию по услугам и продуктам\n"
        "• AI-ассистентов для поддержки и продаж\n\n"

        "<b>Как строится работа:</b>\n"
        "1️⃣ анализ бизнес-процесса и задач\n"
        "2️⃣ проектирование сценариев и логики бота\n"
        "3️⃣ разработка, тестирование и внедрение системы\n\n"

        "В этом боте можно посмотреть мои проекты, примеры решений и формат сотрудничества."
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
async def back_home(call: CallbackQuery, state: FSMContext):
    await state.clear()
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

    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "portfolio")
    except Exception as e:
        logging.error(f"[ANALYTICS portfolio ERROR] {e}")

    text = (
        "📂 <b>Проекты и реализованные решения</b>\n\n"

        "Ниже — примеры систем, которые я проектировал и внедрял.\n"
        "Каждый бот создавался под конкретную бизнес-задачу: автоматизация, обработка лидов, консультации и AI-ассистенты.\n\n"

        "🔥 <b>Ключевые проекты</b>\n"
        "• <u>@KnowledgePilotBot</u> — AI-ассистент с базой знаний: отвечает на вопросы, анализирует информацию и помогает быстро находить нужные данные\n"
        "• <u>@mySoulRelaxBot</u> — консультационный бот для услуг с логикой сопровождения клиента\n"
        "• <u>@mySoulTarotBot</u> — сложная диалоговая система с ветвящейся логикой взаимодействия\n"
        "• <u>@AfterDarkStayBot</u> — сценарный бот с навигацией по контенту и интерактивным взаимодействием\n\n"

        "<b>Автоматизация записи и клиентских обращений</b>\n"
        "• @myMassageSoulBot — система онлайн-записи на услуги без ручной переписки\n"
        "• @DariaHairProBot — автоматизация записи, консультаций и взаимодействия с клиентами\n"
        "• @SofaMasterBot — приём заявок на услуги и первичная квалификация клиентов\n\n"

        "<b>Системы обработки заявок и лидогенерации</b>\n"
        "• @LeadHarvesterBot — сбор, структурирование и обработка лидов\n"
        "• @myClientFlowBot — фиксация заявок и управление клиентскими данными\n"
        "• SimpleCRMbot — упрощённая CRM-система прямо внутри Telegram\n\n"

        "<b>AI и интеллектуальные диалоговые системы</b>\n"
        "• @SmartCloser15Bot — AI-ассистент для объяснения услуг и работы с возражениями\n"
        "• @LifeSenseAIbot — AI-ассистент для психологических консультаций\n\n"

        "🌐 <a href='https://xolldaveres.github.io/#top'>Описание проектов на сайте</a>\n\n"

        "Я не использую шаблонные решения.\n"
        "Каждый проект начинается с анализа задачи, проектирования логики и создания системы под конкретные процессы бизнеса."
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
        "💼 <b>Формат сотрудничества</b>\n\n"

        "<b>Разработка Telegram-ботов</b>\n"
        "Создание ботов под конкретные задачи:\n"
        "заявки, запись клиентов, навигация по услугам, клиентские кабинеты.\n\n"

        "<b>Проектирование систем</b>\n"
        "Когда нужен не просто бот, а продуманная логика:\n"
        "сценарии взаимодействия, структура данных, интеграции.\n\n"

        "<b>AI-ассистенты</b>\n"
        "Использование ИИ для консультаций, поддержки клиентов\n"
        "и автоматизации первичного общения.\n\n"

        "<b>Интеграции</b>\n"
        "Google Sheets, CRM, внешние сервисы и API.\n\n"

        "Каждый проект начинается с обсуждения задачи и архитектуры решения."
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
        "📍 <b>Где используют Telegram-ботов</b>\n\n"

        "Telegram-боты часто становятся удобной точкой входа для клиентов.\n"
        "Они позволяют автоматизировать часть коммуникации и упростить процессы.\n\n"

        "<b>Частые сферы применения:</b>\n"
        "• салоны красоты и мастера услуг\n"
        "• психологи и консультанты\n"
        "• онлайн-курсы и образовательные проекты\n"
        "• студии и мастерские\n"
        "• сервисные компании\n"
        "• небольшие команды без собственной CRM\n\n"

        "<b>Что обычно автоматизируют:</b>\n"
        "— сбор заявок\n"
        "— запись клиентов\n"
        "— ответы на частые вопросы\n"
        "— навигацию по услугам\n"
        "— первичную квалификацию клиента\n\n"

        "Такие системы позволяют снизить нагрузку на команду\n"
        "и сделать процесс общения с клиентами более структурированным."
    )

    await call.message.answer(text, reply_markup=back_menu())


# =========================
# LEAD FORM
# =========================
@router.callback_query(F.data == "leave_request")
async def leave_request(call: CallbackQuery, state: FSMContext):
    if not call.message or call.message.chat.type != "private":
        await call.answer("Для заявки открой личный чат с ботом.", show_alert=True)
        return
    try:
        register_user(call.from_user)
        log_event(call.from_user.id, "lead_start")
    except Exception as e:
        logging.error(f"[ANALYTICS lead_start ERROR] {e}")

    await state.clear()
    await state.set_state(LeadForm.name)
    await call.message.answer(
        "✍️ Как тебя зовут? Для отмены отправь /cancel.",
        reply_markup=back_menu()
    )


@router.message(Command("cancel"))
async def cancel_form(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer(
        "Форма закрыта. Уже сохранённые заявки остаются в базе.",
        reply_markup=main_menu(msg.from_user.id),
    )


@router.message(LeadForm.name)
async def lead_name(msg: Message, state: FSMContext):
    name = (msg.text or "").strip()
    if not name or name.startswith("/") or not name.isprintable() or len(name) > 80:
        await msg.answer(
            "Напиши, пожалуйста, имя в одну строку, до 80 символов."
        )
        return

    await state.update_data(name=name)
    await state.set_state(LeadForm.contact)
    await msg.answer(
        "📲 Оставь удобный контакт: @username или телефон.",
        reply_markup=back_menu(),
    )


@router.message(LeadForm.contact)
async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    contact = (msg.text or "").strip()
    if contact == "/retry":
        contact = data.get("pending_contact", "")
    username = re.fullmatch(r"@[a-zA-Z][a-zA-Z0-9_]{4,31}", contact)
    phone = (re.fullmatch(r"\+?[0-9 ()-]{7,35}", contact)
             and 7 <= sum(c.isdigit() for c in contact) <= 15)
    if not username and not phone:
        await msg.answer(
            "Нужен контакт, чтобы я мог ответить. Напиши @username или телефон из 7–15 цифр."
        )
        return

    name = data.get("name", "—")

    try:
        await asyncio.to_thread(save_lead, msg.from_user.id, name, contact)
    except sqlite3.Error as error:
        logging.warning("Lead write failed (%s)", type(error).__name__)
        await state.update_data(pending_contact=contact)
        await msg.answer(
            "Не удалось сохранить заявку. Нажми /retry, чтобы повторить, "
            "или отправь другой контакт. Возврат в меню отменит заявку.",
            reply_markup=back_menu(),
        )
        return

    # Запись уже зафиксирована. Сбой отправки сообщения не должен повторять INSERT.
    await state.clear()
    text = (
        "📩 <b>Новая заявка</b>\n\n"
        f"👤 Имя: {escape(name)}\n"
        f"📲 Контакт: {escape(contact)}\n"
        f"🆔 User ID: <code>{msg.from_user.id}</code>\n"
        f"⌚ Время: {now_str()}"
    )

    notified = False
    try:
        if OWNER_ID:
            await bot.send_message(OWNER_ID, text)
            notified = True
    except Exception as e:
        logging.warning("Owner notification failed (%s)", type(e).__name__)

    if not notified:
        await msg.answer(
            "Заявка сохранена. Отправка уведомления владельцу не подтверждена. "
            "Повторно отправлять заявку не нужно.",
            reply_markup=main_menu(msg.from_user.id),
        )
        return

    await msg.answer(
        "✅ Спасибо! Заявка сохранена.\n\n"
        "Я свяжусь с тобой по указанному контакту,\n"
        "чтобы обсудить задачу и возможное решение.\n\n"
        "Пока можешь посмотреть примеры проектов в боте.",
        reply_markup=main_menu(msg.from_user.id),
    )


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
