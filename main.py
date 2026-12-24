"""SmartCloserBot. Private chats only. Nothing connects or opens a DB on import."""

import asyncio
import logging
import os
import re
import sqlite3
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import AiogramError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.callback_answer import CallbackAnswerMiddleware
from dotenv import load_dotenv

from delivery import Rejected, card, deliver, worker
from store import DIRECT, MAX_PAGE, Store

DB_PATH = Path(__file__).with_name("bot.db")
STAGES = {"new": "ожидает ответа", "taken": "в работе", "done": "закрыта", "archive": "в архиве"}
LOG = logging.getLogger(__name__)
# Populated by main() or an isolated test fixture. One bot per process.
bot: Bot
OWNER_ID: int
store: Store


class LeadForm(StatesGroup):
    name = State()
    contact = State()


PAGES = {
    "portfolio": (
        "Примеры работ",
        (
            "<b>С чего начать знакомство</b>\n\n"
            "• <a href='https://xolldaveres.github.io/cases/booking.html'>Запись на массаж</a>. "
            "Сверьте время в подтверждении клиента и расписании специалиста.\n\n"
            "• <a href='https://xolldaveres.github.io/examples/knowledge-ai.html'>Проверка ответа по инструкции</a>. "
            "Посмотрите, какие лишние пункты модель включила в ссылку.\n\n"
            "• SmartCloser. Форма заявки и история сбоя доступны в разделе «Как проверяю»."
        ),
    ),
    "cases": (
        "Как проверяю",
        (
            "<b>Что будет, если база недоступна?</b>\n\n"
            "В ранней версии бот мог поблагодарить за заявку даже после отказа базы. "
            "На стенде запись блокирует триггер SQLite. "
            "Теперь при ошибке бот предлагает повторить отправку или отменить её.\n\n"
            "Если данные уже записаны, а уведомление не ушло, в этой версии за повтор отвечает очередь. "
            "Номер заявки сохраняется.\n\n"
            "<a href='https://github.com/XolldaVeres/SmartCloserBot/tree/follow-up-queue/tests'>"
            "Открытые тесты этой версии</a> · обмен с Telegram имитируется."
        ),
    ),
    "prices": (
        "Формат работы",
        (
            "<b>Как оценить задачу</b>\n\n"
            "Опишите, кто будет пользоваться ботом и где должен появиться результат. "
            "Например, мастер открывает список записей на завтра.\n\n"
            "Можно начать с одной доработки. Обсудим критерий приёмки, сроки и стоимость до начала работы."
        ),
    ),
    "use_cases": (
        "Что автоматизировать",
        (
            "<b>Что сейчас приходится делать вручную?</b>\n\n"
            "• Согласовывать время в переписке → показать свободные интервалы.\n"
            "• Переносить контакты → сохранять заявку при заполнении формы.\n"
            "• Искать потерянные уведомления → видеть очередь и повторять доставку."
        ),
    ),
}


def button(label, action):
    return InlineKeyboardButton(text=label, callback_data=action)


def main_menu(user_id: int) -> InlineKeyboardMarkup:
    rows = [
        [button(PAGES[key][0], key) for key in pair]
        for pair in (("portfolio", "cases"), ("prices", "use_cases"))
    ]
    rows.extend(
        [
            [button("Оставить заявку", "leave_request")],
            [
                InlineKeyboardButton(
                    text="Портфолио на сайте", url="https://xolldaveres.github.io/"
                )
            ],
        ]
    )
    if user_id == OWNER_ID:
        rows.append(
            [button("Статистика", "admin_stats"), button("Доставка", "admin_queue")]
        )
        rows.append([button("Открытые заявки", "admin_inbox")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_menu(*, request=False):
    rows = [[button("Оставить заявку", "leave_request")]] if request else []
    rows.append([button("Назад в меню", "back_home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def source_tag(text: str) -> str:
    fields = text.split(maxsplit=1)
    if len(fields) <= 1:
        return DIRECT
    return (
        fields[1]
        if re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", fields[1])
        else "(некорректная)"
    )


async def record(user_id, kind, source=DIRECT):
    try:
        await asyncio.to_thread(store.event, user_id, kind, source)
    except sqlite3.Error as exc:
        # Browsing the portfolio does not depend on analytics.
        LOG.warning("analytics unavailable (%s)", type(exc).__name__)


async def start_handler(msg: Message, state: FSMContext):
    await state.clear()
    await record(
        msg.from_user.id, "start", source_tag(msg.text or msg.caption or "/start")
    )
    await msg.answer(
        f"Здравствуйте, {escape(msg.from_user.first_name or 'гость')}!\n\n"
        "Здесь собраны работы Василия Осипова по автоматизации и проверке ИИ. "
        "Можно проверить примеры и оставить контакт для обсуждения задачи.\n\n"
        "Команда /status покажет номер последней сохранённой заявки.",
        reply_markup=main_menu(msg.from_user.id),
    )


async def back_home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await record(call.from_user.id, "back_home")
    await call.message.answer(
        "Что вас интересует?", reply_markup=main_menu(call.from_user.id)
    )


async def page(call: CallbackQuery, state: FSMContext):
    await state.clear()
    # Old "reviews" buttons point to verifiable technical evidence.
    key = "cases" if call.data == "feedback" else call.data
    await record(call.from_user.id, key)
    await call.message.answer(PAGES[key][1], reply_markup=back_menu(request=True))


async def leave_request(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await record(call.from_user.id, "lead_start")
    await state.set_state(LeadForm.name)
    await call.message.answer(
        "Как к вам обращаться? После отправки контакта бот сохранит имя, контакт, "
        "Telegram ID и метку первого входа для владельца. Отменить можно кнопкой ниже или /cancel.",
        reply_markup=back_menu(),
    )


async def cancel(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer(
        "Ввод завершён. Уже сохранённые заявки остаются в базе.",
        reply_markup=main_menu(msg.from_user.id),
    )


async def lead_name(msg: Message, state: FSMContext):
    name = (msg.text or "").strip()
    if not 1 <= len(name) <= 80 or name.startswith("/") or not name.isprintable():
        await msg.answer("Напишите имя в одну строку, до 80 символов.")
        return
    await state.update_data(name=name)
    await state.set_state(LeadForm.contact)
    await msg.answer(
        "Укажите @username или телефон. Например, @example. "
        "При отправке этого сообщения заявка будет сохранена.",
        reply_markup=back_menu(),
    )


def valid_contact(value: str) -> bool:
    if re.fullmatch(r"@[a-zA-Z][a-zA-Z0-9_]{4,31}", value):
        return True
    return (
        re.fullmatch(r"\+?[0-9 ()-]{7,35}", value) is not None
        and 7 <= sum(c.isdigit() for c in value) <= 15
    )


async def send_owner(owner: int, text: str):
    try:
        await bot.send_message(owner, text)
    except AiogramError as exc:
        raise Rejected(type(exc).__name__, getattr(exc, "retry_after", 0)) from None


async def lead_contact(msg: Message, state: FSMContext):
    data = await state.get_data()
    contact = (msg.text or "").strip()
    pending_id = data.get("pending_message_id")
    message_id = pending_id or msg.message_id
    if contact == "/retry":
        contact = data.get("pending_contact", "")
    if not valid_contact(contact):
        await msg.answer(
            "Нужен контакт для ответа. Укажите @username или телефон из 7–15 цифр."
        )
        return

    try:
        lead_id = await asyncio.to_thread(
            store.submit,
            msg.from_user.id,
            message_id,
            data["name"],
            contact,
            **({"recover_existing": True} if pending_id is not None else {}),
        )
    except sqlite3.Error as exc:
        LOG.warning("submission failed (%s)", type(exc).__name__)
        # A retry is the same operation, even if the previous commit succeeded
        # and its acknowledgement was lost.
        await state.update_data(pending_contact=contact, pending_message_id=message_id)
        await msg.answer(
            "Не удалось сохранить заявку или подтвердить сохранение. Нажмите /retry, чтобы повторить, "
            "или отправьте другой контакт. Возврат в меню закроет форму; уже сохранённые заявки останутся.",
            reply_markup=back_menu(),
        )
        return
    except ValueError:
        await msg.answer(
            "Проверьте последнюю заявку через /status и отправьте контакт новым сообщением."
        )
        return

    receipt_note = ""
    if pending_id is not None:
        try:
            committed = await asyncio.to_thread(store.lead, lead_id)
            if committed is not None and committed["contact"] != contact:
                receipt_note = "Сохранён прежний контакт; он не изменён. Для новой заявки откройте форму заново.\n"
        except sqlite3.Error:
            receipt_note = "Если прежде был сохранён прежний контакт, он не изменён.\n"
    await state.clear()
    notified = False
    try:
        await deliver(store, send_owner, OWNER_ID, lead_id)
        entry = await asyncio.to_thread(store.notification, lead_id)
        notified = entry is not None and entry["status"] == "sent"
    except sqlite3.Error as exc:
        LOG.warning("delivery result unavailable (%s)", type(exc).__name__)

    result = (
        "Telegram принял уведомление для владельца."
        if notified
        else "Отправка уведомления владельцу не подтверждена."
    )
    await msg.answer(
        f"Заявка сохранена под №{lead_id}. {result}\n"
        f"{receipt_note}"
        "Повторно отправлять заявку не нужно. Проверить статус можно через /status.",
        reply_markup=main_menu(msg.from_user.id),
    )


async def no_pending(msg: Message):
    await msg.answer(
        "В памяти нет незавершённой попытки. Проверьте /status. "
        "Если нужной заявки нет, начните заново через /start."
    )


async def status(msg: Message):
    try:
        row = await asyncio.to_thread(store.latest, msg.from_user.id)
    except sqlite3.Error:
        await msg.answer("Не удалось проверить статус. Попробуйте позже.")
        return
    if row:
        result = (
            "Telegram принял уведомление для владельца."
            if row["status"] == "sent"
            else "Доставка уведомления не подтверждена."
        )
        await msg.answer(
            f"Последняя заявка №{row['id']} · {STAGES[row['stage']]} · {escape(row['created_at'] or '—')}\n{result}"
        )
    else:
        await msg.answer("Сохранённых заявок нет. Начать можно через /start.")


def stats_text(page_number: int) -> str:
    totals, sources = store.stats(OWNER_ID, page_number)
    lines = [
        "<b>Воронка за всё время</b> · без владельца",
        f"Пользователи · {totals['users']}   /start · {totals['starts']}",
        f"Кейсы · {totals['cases']}   Открыли форму · {totals['forms']}",
        f"Сохранено заявок · {totals['leads']}",
        "",
        f"<b>Первый учтённый /start</b> · стр. {page_number}",
        "Вошли / оставили заявку (чел.) / всего заявок",
    ]
    lines.extend(
        f"<code>{escape(row['source'])}</code> · {row['starts']} / {row['converted']} / {row['leads']}"
        for row in sources
    )
    lines.append(
        "Метки задаёт ссылка или отправитель. Без данных учтены и старые заявки."
    )
    if len(sources) == 10:
        lines.append(f"Следующая страница · /stats {page_number + 1}")
    return "\n".join(lines)


def queue_text(page_number: int) -> str:
    counts, rows = store.queue(page_number)
    lines = [
        f"<b>Уведомления</b> · стр. {page_number}",
        f"Ожидают · {counts.get('pending', 0)}   В работе · {counts.get('sending', 0)}",
        f"Telegram принял · {counts.get('sent', 0)}   Остановлены · {counts.get('dead', 0)}",
        "",
    ]
    pause = store.paused_until()
    if pause:
        until = datetime.fromtimestamp(pause, UTC).strftime("%d.%m %H:%M:%S")
        lines.append(f"Пауза по ограничению Telegram до {until} UTC.")
    for row in rows:
        when = datetime.fromtimestamp(row["due"], UTC).strftime("%d.%m %H:%M:%S")
        state = {
            "dead": "остановлено",
            "pending": f"повтор с {when} UTC",
            "sending": f"в работе до {when} UTC",
        }[row["status"]]
        lines.append(
            f"№{row['lead_id']} · {state} · попыток {row['total']} · {escape(row['error'] or '—')}"
        )
    lines.append(
        "Карточка · /lead НОМЕР\nВернуть остановленное уведомление · /requeue НОМЕР"
    )
    if len(rows) == 10:
        lines.append(f"Следующая страница · /queue {page_number + 1}")
    return "\n".join(lines)


async def admin_reply(msg: Message, action: str, number: int):
    try:
        if action in ("stats", "queue"):
            text = await asyncio.to_thread(
                stats_text if action == "stats" else queue_text, number
            )
        elif action == "inbox":
            rows = await asyncio.to_thread(store.inbox, OWNER_ID, number)
            lines = [f"<b>Открытые заявки · стр. {number}</b>"]
            for row in rows:
                lines.append(f"№{row['id']} · {STAGES[row['stage']]} · {escape(row['created_at'][:16].replace('T',' '))} UTC")
            if not rows:
                lines.append("Здесь нет открытых заявок.")
            else:
                lines.append("Карточка /lead НОМЕР · Взять /take НОМЕР · Закрыть /done НОМЕР")
            if len(rows) == 10:
                lines.append(f"Дальше /inbox {number + 1}")
            text = "\n".join(lines)
        elif action in ("take", "done"):
            changed = await asyncio.to_thread(store.progress, OWNER_ID, number, action)
            if changed:
                stage = STAGES["taken" if action=="take" else "done"]
                text = f"Заявка №{number} {stage}. Открытые заявки /inbox"
            else:
                text = "Сначала проверьте /inbox. Закрыть можно только заявку в работе."
        elif action == "lead":
            row = await asyncio.to_thread(store.lead, number)
            text = card(row) if row else "Заявка не найдена."
        elif action == "requeue":
            changed = await asyncio.to_thread(store.requeue, number)
            text = (
                "Уведомление возвращено в очередь."
                if changed
                else "Нельзя повторить. Проверьте номер и состояние через /queue."
            )
        else:
            return
    except sqlite3.Error:
        text = "База недоступна. Проверьте состояние очереди позже."
    await msg.answer(text, reply_markup=back_menu())


async def admin_command(msg: Message):
    if msg.from_user.id != OWNER_ID or msg.chat.id != OWNER_ID:
        return
    command, *args = (msg.text or msg.caption or "").split()
    action = command.split("@", 1)[0].lstrip("/").lower()
    if not args and action in ("stats", "queue", "inbox"):
        args = ["1"]
    if len(args) != 1 or not re.fullmatch(r"[1-9][0-9]{0,17}", args[0]):
        await msg.answer("Укажите положительный номер, например /lead 7.")
        return
    if action in ("stats", "queue", "inbox") and int(args[0]) > MAX_PAGE:
        await msg.answer(f"Укажите номер страницы от 1 до {MAX_PAGE}.")
        return
    await admin_reply(msg, action, int(args[0]))


async def admin_callback(call: CallbackQuery):
    if call.from_user.id == OWNER_ID and call.message.chat.id == OWNER_ID:
        await admin_reply(call.message, call.data.removeprefix("admin_"), 1)


def dispatcher() -> Dispatcher:
    router = Router()
    router.message.filter(
        F.chat.type == "private",
        F.from_user,
        lambda msg: msg.from_user.id == msg.chat.id,
    )
    router.callback_query.filter(
        F.message.chat.type == "private",
        F.message.func(lambda m: isinstance(m, Message)),
        lambda call: call.message.chat.id == call.from_user.id,
    )
    router.callback_query.middleware(CallbackAnswerMiddleware(pre=True))
    router.message.register(start_handler, Command("start"))
    router.message.register(cancel, Command("cancel"))
    router.message.register(status, Command("status"))
    router.message.register(admin_command, Command("stats", "queue", "lead", "requeue", "inbox", "take", "done"))
    router.message.register(lead_name, LeadForm.name)
    router.message.register(lead_contact, LeadForm.contact)
    router.message.register(no_pending, Command("retry"))
    router.callback_query.register(back_home, F.data == "back_home")
    router.callback_query.register(leave_request, F.data == "leave_request")
    router.callback_query.register(
        admin_callback, F.data.in_({"admin_stats", "admin_queue", "admin_inbox"})
    )
    router.callback_query.register(page, F.data.in_(set(PAGES) | {"feedback"}))
    dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
    dp.include_router(router)
    return dp


async def main():
    global bot, OWNER_ID, store
    load_dotenv(Path(__file__).with_name(".env"))
    token = os.getenv("TOKEN", "").strip()
    owner = os.getenv("OWNER_ID", "").strip()
    if not token or not re.fullmatch(r"[1-9][0-9]{0,17}", owner):
        raise SystemExit("Задайте TOKEN и положительный OWNER_ID личного чата.")
    OWNER_ID = int(owner)
    store = Store(os.getenv("SMARTCLOSER_DB") or DB_PATH)
    async with Bot(
        token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    ) as bot:
        store.initialize(OWNER_ID, bot_id=bot.id)
        dp = dispatcher()
        # Exit polling on an unexpected worker crash rather than silently losing background delivery.
        async with asyncio.TaskGroup() as tasks:
            delivery = tasks.create_task(worker(store, send_owner, OWNER_ID))
            try:
                await dp.start_polling(bot, close_bot_session=False)
            finally:
                delivery.cancel()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
