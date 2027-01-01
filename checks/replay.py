"""Offline acceptance checks using actual aiogram routing and disposable SQLite."""
import asyncio
from collections import Counter
import hashlib
import importlib.util
import logging
import os
from pathlib import Path
import socket
import sqlite3
import tempfile
from contextlib import closing
from unittest.mock import patch

import aiogram
from aiogram.methods import AnswerCallbackQuery, SendMessage
from aiogram.types import Update

SOURCE = Path(__file__).resolve().parents[1] / "main.py"
OWNER, USER = 7, 42


class Probe:
    """A new module, dispatcher, in-memory form and empty DB per scenario."""

    def __init__(self, path):
        target = path / "main.py"
        target.write_bytes(SOURCE.read_bytes())
        spec = importlib.util.spec_from_file_location("isolated_smartcloser", target)
        self.app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.app)
        self.app.bot.session.make_request = self.transport
        self.counts = Counter()
        self.block_delivery = False

    async def transport(self, bot, method, timeout=None):
        if isinstance(method, AnswerCallbackQuery):
            self.counts["popup"] += 1
            return True
        if not isinstance(method, SendMessage):
            raise AssertionError("Unexpected Telegram method")
        if method.chat_id == OWNER:
            self.counts["attempts"] += 1
            if self.block_delivery:
                raise OSError("offline")
            self.counts["delivered"] += 1
        elif method.chat_id == USER:
            if "Заявка сохранена" in method.text:
                self.counts["receipts"] += 1
            if "не подтверждена" in method.text:
                self.counts["uncertain"] += 1
        else:
            raise AssertionError("Unexpected destination")
        return True

    def event(self, seq, text, callback=False, group=False):
        sender = {"id": USER, "is_bot": False, "first_name": "Тест"}
        msg = {"message_id": seq, "date": 1800000000, "from": sender,
               "chat": {"id": -1, "type": "group"} if group else {"id": USER, "type": "private"},
               "text": text}
        payload = {"message": msg}
        if callback:
            msg["from"] = {"id": 101, "is_bot": True, "first_name": "Бот"}
            payload = {"callback_query": {"id": str(seq), "from": sender,
                       "message": msg, "chat_instance": "offline", "data": text}}
        update = Update.model_validate({"update_id": seq, **payload},
                                       context={"bot": self.app.bot})
        return self.app.dp.feed_update(self.app.bot, update)

    async def form(self, first):
        await self.event(first, "leave_request", callback=True)
        await self.event(first + 1, "Тест")

    def sql(self, statement):
        with closing(sqlite3.connect(self.app.DB_PATH)) as db, db:
            return db.execute(statement).fetchall()

    def check(self, title, expected):
        rows = self.sql("SELECT COUNT(*) FROM leads")[0][0]
        observed = (rows, *(self.counts[k] for k in ("attempts", "delivered", "receipts")))
        print(f"{title} | " + " | ".join(map(str, observed)))
        if expected != observed:
            raise AssertionError(f"{title} — ожидалось {expected}, получено {observed}")


async def scenario(probe, case):
    if case == "group":
        await probe.event(1, "leave_request", callback=True, group=True)
        if probe.counts["popup"] != 1:
            raise AssertionError("Нет предупреждения о личном чате")
        probe.check("Заявка из группы отклонена", (0, 0, 0, 0))
        return
    await probe.form(1)
    if case == "repeat":
        await asyncio.gather(*(probe.event(3, "@example") for _ in range(8)))
        probe.check("Повтор одного события 8 раз", (1, 1, 1, 1))
    elif case == "independent":
        await probe.event(3, "@example")
        await probe.form(4)
        await probe.event(6, "@example")
        probe.check("Две независимые заявки", (2, 2, 2, 2))
    elif case == "input":
        await probe.event(3, "/unknown")
        await probe.event(4, "прочее")
        probe.check("Команда и текст вместо контакта", (0, 0, 0, 0))
        await probe.event(5, "+0 (000) 000-00-00")
        probe.check("После ввода телефона", (1, 1, 1, 1))
    elif case == "outage":
        probe.sql("""CREATE TRIGGER stop BEFORE INSERT ON leads
                     BEGIN SELECT RAISE(ABORT, 'fixture'); END""")
        await probe.event(3, "@example")
        probe.check("Отказ записи", (0, 0, 0, 0))
        probe.sql("DROP TRIGGER stop")
        await asyncio.gather(probe.event(4, "/retry"), probe.event(5, "/retry"))
        probe.check("Восстановление и два повтора", (1, 1, 1, 1))
    elif case == "ignore":
        probe.sql("""CREATE TRIGGER skip BEFORE INSERT ON leads
                     BEGIN SELECT RAISE(IGNORE); END""")
        await probe.event(3, "@example")
        probe.check("Пропуск записи без исключения", (0, 0, 0, 0))
    elif case == "removed":
        probe.sql("""CREATE TRIGGER undo AFTER INSERT ON leads
                     BEGIN DELETE FROM leads WHERE id = NEW.id; END""")
        await probe.event(3, "@example")
        probe.check("Запись удалена триггером", (0, 0, 0, 0))
    elif case == "owner":
        probe.block_delivery = True
        await probe.event(3, "@example")
        probe.check("Сбой уведомления", (1, 1, 0, 1))
        if probe.counts["uncertain"] != 1:
            raise AssertionError("Не показана оговорка о доставке")
    elif case == "cancel":
        await probe.event(3, "/cancel")
        await probe.event(4, "@example")
        probe.check("Отмена по команде", (0, 0, 0, 0))


async def main():
    print("main.py SHA-256", hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    print(f"aiogram {aiogram.__version__} · SQLite {sqlite3.sqlite_version} · локальная имитация Telegram")
    print("Сценарий | Заявки | Попытки уведомить | Принято имитатором | Подтверждения клиенту")
    failures = []
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with patch.dict(os.environ, {"TOKEN": "101:offline", "OWNER_ID": str(OWNER)}, clear=True), \
             patch("dotenv.load_dotenv", return_value=False), \
             patch.object(socket.socket, "connect", side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS")):
            for case in ("repeat", "independent", "outage", "owner", "ignore", "removed", "cancel",
                         "input", "group"):
                with tempfile.TemporaryDirectory() as work:
                    probe = Probe(Path(work))
                    try:
                        await scenario(probe, case)
                    except AssertionError as error:
                        failures.append(str(error))
                    finally:
                        await probe.app.bot.session.close()
                        await probe.app.dp.fsm.close()
    finally:
        logging.disable(previous)
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    asyncio.run(main())
