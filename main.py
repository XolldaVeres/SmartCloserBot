# ================================
#  BOT MAKER — ПОРТФОЛИО-БОТ (FULL)
#  Примеры работ, тарифы, заявка, ИИ-демо
#  + КЕЙСЫ (альбомом: 3 фото в связке + текст)
#  + ОТЗЫВЫ (картинками)
#
#  OpenAI -> YandexGPT
#  Google Sheets -> УДАЛЕНО (как лишнее)
#  Один файл main.py (MVP-friendly)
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
YANDEX_MODEL = os.getenv(
    "YANDEX_MODEL",
    "gpt://b1gv7cakhjte8jqbjhv1/yandexgpt/rc"
).strip()
YANDEX_TIMEOUT_SEC = int(os.getenv("YANDEX_TIMEOUT_SEC", "30") or 30)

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
            [InlineKeyboardButton(
                text="🌐 Мой сайт",
                url="https://xolldaveres.github.io/#top"
            )],
        ]
    )

def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_home")]
        ]
    )
# =========================
# START
# =========================
@router.message(Command("start"))
async def start_handler(msg: Message, state: FSMContext):
    await state.clear()

    name = msg.from_user.first_name or "друг"
    greet = f"👋 Привет, {name}!\n\n"

    caption = (
        f"{greet}"
        "Я проектирую Telegram- и ИИ-решения для бизнеса.\n\n"
        "Не просто делаю ботов — выстраиваю систему, которая закрывает конкретную задачу:\n"
        "заявки, запись, консультации, первичную обработку клиентов, поддержку.\n\n"
        "Мой подход — сначала понять бизнес-процесс и боль,\n"
        "потом спроектировать решение и довести его до рабочего результата.\n\n"
        "Работаю как проектный архитектор:\n"
        "— формирую логику\n"
        "— настраиваю сценарии\n"
        "— при необходимости подключаю ИИ и автоматизацию\n\n"
        "Здесь ты можешь посмотреть реальные кейсы,\n"
        "понять формат работы и решить, подойдёт ли это под твою задачу."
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
    await call.message.answer(
        "Чем могу помочь сейчас?",
        reply_markup=main_menu()
    )

# =========================
# PORTFOLIO
# =========================
@router.callback_query(F.data == "portfolio")
async def portfolio_handler(call: CallbackQuery):
    text = (
        "📂 <b>Проекты и реализованные решения</b>\n\n"
        "Ниже — примеры систем, которые решают конкретные задачи бизнеса.\n\n"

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
        "Каждый проект — под задачу, а не под шаблон.\n"
        "Если процесс нестандартный — это нормально, с этого и начинается проектирование."
    )

    await call.message.answer(text, reply_markup=back_menu())

# =========================
# CASES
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

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                headers=headers,
                json=payload,
                timeout=YANDEX_TIMEOUT_SEC,
            ) as resp:
                if resp.status != 200:
                    logging.error(f"[YANDEX GPT HTTP {resp.status}]")
                    return "⚠️ ИИ сейчас недоступен. Попробуй позже."

                data = await resp.json()
                return data["result"]["alternatives"][0]["message"]["text"].strip()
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
    await msg.answer(
        "🔄 Сессию сбросил. Можно начать заново — /start"
    )


# =========================
# MAIN
# =========================
async def main():
    logging.info("🚀 SmartCloserBot запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
