"""Run real aiogram dispatch and FSM with a fake transport, synthetic updates and a temp DB."""

import asyncio
import sqlite3
import unittest
from contextlib import closing
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import ClientDecodeError, TelegramRetryAfter
from aiogram.methods import AnswerCallbackQuery, SendMessage
from aiogram.types import Update

import main
from store import MAX_TRIES, Store

OWNER = 7
USER = 42


class Transport(BaseSession):
    def __init__(self):
        super().__init__()
        self.sent = []
        self.ack = []
        self.outage = False
        self.slow = False
        self.bad_data = False

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, AnswerCallbackQuery):
            self.ack.append(method.callback_query_id)
            return True
        if not isinstance(method, SendMessage):
            raise TypeError(type(method).__name__)
        if method.chat_id == OWNER and self.bad_data:
            raise ClientDecodeError(
                "secret", ValueError("broken"), {"contact": "private"}
            )
        if method.chat_id == OWNER and self.slow:
            raise TelegramRetryAfter(method=method, message="secret", retry_after=45)
        if method.chat_id == OWNER and self.outage:
            raise OSError("offline")
        self.sent.append(method)
        return True

    async def stream_content(self, *args, **kwargs):
        raise AssertionError("unexpected network read")
        yield

    async def close(self):
        pass


class Routes(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.now = 1_800_000_000
        self.db = Store(self.path, lambda: self.now)
        self.db.initialize(OWNER, bot_id=101)
        self.api = Transport()
        self.bot = Bot(
            token="101:offline",
            session=self.api,
            default=DefaultBotProperties(parse_mode="HTML"),
        )
        self.addAsyncCleanup(self.bot.session.close)
        self.enterContext(
            patch.multiple(
                main, OWNER_ID=OWNER, store=self.db, bot=self.bot, create=True
            )
        )
        self.dp = main.dispatcher()
        self.seq = count(1)

    def update(self, text, actor=USER, callback=False, chat_id=None):
        seq = next(self.seq)
        uid = actor if chat_id is None else chat_id
        sender = {"id": actor, "is_bot": False, "first_name": "Анна <A&B>"}
        message = {
            "message_id": seq,
            "date": self.now,
            "chat": {"id": uid, "type": "private" if uid > 0 else "group"},
            "from": sender,
            "text": text,
        }
        payload = {"message": message}
        if callback:
            message["from"] = {"id": 101, "is_bot": True, "first_name": "Бот"}
            payload = {
                "callback_query": {
                    "id": str(seq),
                    "from": sender,
                    "message": message,
                    "data": text,
                    "chat_instance": "demo",
                }
            }
        return Update.model_validate(
            {"update_id": seq, **payload}, context={"bot": self.bot}
        )

    async def send(self, *args, **kwargs):
        update = self.update(*args, **kwargs)
        await self.dp.feed_update(self.bot, update)

    async def form(self):
        await self.send("leave_request", callback=True)
        await self.send("Имя <A&B>")

    def texts(self, uid=USER):
        return [s.text for s in self.api.sent if s.chat_id == uid]

    async def test_no_photos_first_source_and_accessible_owner_stats(self):
        await self.send("/start t_1")
        self.assertIn("Анна &lt;A&amp;B&gt;", self.texts()[0])
        for page in [*main.PAGES, "feedback"]:
            await self.send(page, callback=True)
            self.assertIn("leave_request", str(self.api.sent[-1].reply_markup))
        await self.send("/start t_2")
        await self.form()
        await self.send("@example")
        self.assertEqual(self.db.lead(1)["source"], "t_1")
        self.assertIn("Заявка сохранена", self.texts()[-1])
        self.assertIn("Имя &lt;A&amp;B&gt;", self.texts(OWNER)[0])
        await self.send("admin_stats", OWNER, callback=True)
        self.assertIn("t_1</code> · 1 / 1 / 1", self.texts(OWNER)[-1])
        self.assertNotIn("t_2", self.texts(OWNER)[-1])
        self.assertEqual(len(self.api.ack), 7)

    async def test_replayed_updates_create_one_lead_and_notification(self):
        await self.form()
        update = self.update("@example")
        await asyncio.gather(*(self.dp.feed_update(self.bot, update) for _ in range(6)))
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(len(self.texts(OWNER)), 1)
        self.assertEqual(self.db.queue()[0], {"sent": 1})

    async def test_cancel_invalid_contact_and_new_request(self):
        await self.form()
        for invalid in ["", "не контакт", "@bad!", "/bogus", "x" * 4096]:
            await self.send(invalid)
            self.assertIn("Нужен контакт", self.texts()[-1])
        await self.send("/cancel")
        await self.send("@example")
        self.assertIsNone(self.db.latest(USER))
        await self.form()
        await self.send("+7 (000) 000-00-00")
        self.assertEqual(self.db.latest(USER)["id"], 1)

    async def test_reject_broken_sources_and_accept_64_characters(self):
        for tag in ["bad payload", "<b>x</b>", "a" * 65]:
            self.assertEqual(main.source_tag("/start " + tag), "(некорректная)")
        self.assertEqual(main.source_tag("/start t-" + ("A" * 62)), "t-" + ("A" * 62))
        self.assertEqual(main.source_tag("/start"), main.DIRECT)

    async def test_private_status_and_no_admin_data_for_others(self):
        self.db.submit(USER, 1, "Имя", "@secret")
        for cmd in ["/stats", "/queue", "/lead 1", "/requeue 1"]:
            await self.send(cmd, USER)
            await self.send(cmd, OWNER, chat_id=-1)
            await self.send(cmd, OWNER, chat_id=USER)
        await self.send("/start", OWNER, chat_id=-1)
        await self.send("admin_queue", USER, callback=True)
        await self.send("admin_stats", OWNER, callback=True, chat_id=-1)
        self.assertEqual(self.api.sent, [])
        await self.send("/status", USER + 1)
        self.assertIn("заявок нет", self.texts(USER + 1)[-1])
        await self.send("/status")
        self.assertIn("№1", self.texts()[-1])
        await self.send("/lead 1", OWNER)
        self.assertIn("@secret", self.texts(OWNER)[-1])
        await self.send("/queue " + ("9" * 100), OWNER)
        self.assertIn("положительный", self.texts(OWNER)[-1])

    async def test_admin_can_recover_dead_after_owner_outage(self):
        self.api.outage = True
        await self.form()
        with self.assertLogs("delivery", level="WARNING"):
            await self.send("@example")
        self.assertIn("не подтверждена", self.texts()[-1])
        self.api.outage = False
        for _ in range(MAX_TRIES - 1):
            self.now += 600
            self.db.finish(self.db.claim(), error="OSError")
        await self.send("admin_queue", OWNER, callback=True)
        self.assertIn("остановлено", self.texts(OWNER)[-1])
        await self.send("/requeue 1", USER)
        self.assertEqual(self.db.notification(1)["status"], "dead")
        await self.send("/requeue 1", OWNER)
        self.assertEqual(self.db.notification(1)["status"], "pending")
        await self.send("/requeue 1", OWNER)
        self.assertIn("Нельзя", self.texts(OWNER)[-1])

    async def test_database_failure_then_retry_at_dispatch_layer(self):
        await self.form()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "CREATE TRIGGER stop BEFORE INSERT ON notifications BEGIN SELECT RAISE(ABORT,'stop'); END"
            )
        with self.assertLogs("main", level="WARNING"):
            await self.send("@example")
        self.assertIn("/retry", self.texts()[-1])
        self.assertEqual(self.texts(OWNER), [])
        self.assertIsNone(self.db.latest(USER))
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("DROP TRIGGER stop")
        await self.send("/retry")
        await self.send("/retry")
        self.assertEqual(len(self.texts(OWNER)), 1)
        self.assertIn("нет незавершённой", self.texts()[-1])
        await self.send("/status")
        self.assertIn("№1", self.texts()[-1])

    async def test_retry_after_commit_receipt_lost_does_not_duplicate_lead(self):
        # The real transaction commits; the caller receives an ambiguous failure.
        await self.form()
        update = self.update("@example")
        submit = self.db.submit

        def commit_then_lose_receipt(*args):
            submit(*args)
            raise sqlite3.OperationalError("simulated lost commit receipt")

        with patch.object(self.db, "submit", side_effect=commit_then_lose_receipt):
            with self.assertLogs("main", level="WARNING"):
                await self.dp.feed_update(self.bot, update)
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        await self.send("/retry")
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(len(self.texts(OWNER)), 1)
        self.assertIn("№1", self.texts()[-1])
        self.assertEqual(self.db.queue()[0], {"sent": 1})

    async def test_replacement_after_ambiguous_commit_does_not_silently_duplicate(self):
        await self.form()
        submit = self.db.submit

        def commit_then_lose_receipt(*args):
            submit(*args)
            raise sqlite3.OperationalError("simulated lost commit receipt")

        with patch.object(self.db, "submit", side_effect=commit_then_lose_receipt):
            with self.assertLogs("main", level="WARNING"):
                await self.send("@example")
        await self.send("@different")
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(self.db.lead(1)["contact"], "@example")
        self.assertIn("прежний контакт", self.texts()[-1])
        self.assertEqual(len(self.texts(OWNER)), 1)
        # Explicit new form remains possible.
        await self.form()
        await self.send("@different")
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 2)

    async def test_multiple_replacements_after_uncertain_commit_stay_one_operation(self):
        await self.form()
        with patch.object(self.db, "submit", side_effect=sqlite3.OperationalError("before commit")):
            with self.assertLogs("main", level="WARNING"):
                await self.send("@example")
        submit = self.db.submit

        def commit_then_lose_receipt(*args, **kwargs):
            submit(*args, **kwargs)
            raise sqlite3.OperationalError("after commit")

        with patch.object(self.db, "submit", side_effect=commit_then_lose_receipt):
            with self.assertLogs("main", level="WARNING"):
                await self.send("@second")
        await self.send("@third")
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(self.db.lead(1)["contact"], "@second")
        self.assertEqual(len(self.texts(OWNER)), 1)

    async def test_real_retry_after_pauses_other_owner_notifications_across_restart(
        self,
    ):
        await self.form()
        self.api.slow = True
        with self.assertLogs("delivery", level="WARNING") as logs:
            await self.send("@example")
        self.assertNotIn("secret", str(logs.output))
        db = Store(self.path, lambda: self.now)
        db.initialize(OWNER, bot_id=101)
        other = db.submit(USER + 1, 41, "Демо", "@other")
        self.api.slow = False
        await self.send("/queue", OWNER)
        self.assertIn("Пауза", self.texts(OWNER)[-1])
        self.assertIn("TelegramRetryAfter", self.texts(OWNER)[-1])
        self.now += 44
        self.assertIsNone(db.claim(other))
        self.now += 1
        self.assertIsNotNone(db.claim(other))

    async def test_return_to_portfolio_cancels_contact_entry(self):
        await self.form()
        await self.send("portfolio", callback=True)
        await self.send("@example")
        self.assertIsNone(self.db.latest(USER))

    async def test_invalid_page_cannot_overflow_sqlite_offset(self):
        for command in ["/queue", "/stats"]:
            await self.send(f"{command} 999999999999999999", OWNER)
            self.assertIn("номер страницы", self.texts(OWNER)[-1])

    async def test_decode_error_does_not_prevent_receipt_or_future_retry(self):
        await self.form()
        self.api.bad_data = True
        with self.assertLogs("delivery", level="WARNING") as logs:
            await self.send("@example")
        self.assertNotIn("secret", str(logs.output))
        self.assertNotIn("private", str(logs.output))
        self.assertIn("Заявка сохранена", self.texts()[-1])
        self.assertIn("не подтверждена", self.texts()[-1])
        self.assertEqual(self.db.notification(1)["error"], "ClientDecodeError")
        self.assertEqual(self.db.notification(1)["status"], "pending")
        self.now += 15
        self.api.bad_data = False
        await main.deliver(self.db, main.send_owner, OWNER)
        self.assertEqual(self.db.notification(1)["status"], "sent")

    async def test_commands_in_media_captions(self):
        for command, actor in (("/start demo_tag", USER), ("/queue", OWNER)):
            data = self.update(command, actor).model_dump(exclude_none=True)
            data["message"]["caption"] = data["message"].pop("text")
            data["message"]["photo"] = [
                {"file_id": "demo", "file_unique_id": "x", "width": 1, "height": 1}
            ]
            update = Update.model_validate(data, context={"bot": self.bot})
            await self.dp.feed_update(self.bot, update)
        self.assertIn("Уведомления", self.texts(OWNER)[-1])
        self.assertEqual(self.db.stats(OWNER)[1][0]["source"], "demo_tag")

    async def test_owner_inbox_tracks_work_separately_from_delivery(self):
        await self.form()
        await self.send("@example")
        await self.send("/inbox", OWNER)
        self.assertIn("№1", self.texts(OWNER)[-1])
        self.assertNotIn("@example", self.texts(OWNER)[-1])
        await self.send("/take 1", OWNER)
        await self.send("/status")
        self.assertIn("в работе", self.texts()[-1])
        await self.send("/done 1", OWNER)
        await self.send("/status")
        self.assertIn("закрыта", self.texts()[-1])
        self.assertEqual(self.db.notification(1)["status"], "sent")
        await self.send("/inbox", OWNER)
        self.assertNotIn("№1", self.texts(OWNER)[-1])

    async def test_only_owner_can_progress_and_no_skipping(self):
        self.db.submit(USER, 1, "Тест", "@example")
        for cmd in ("/inbox", "/take 1", "/done 1"):
            await self.send(cmd, USER)
            await self.send(cmd, OWNER, chat_id=-1)
        self.assertEqual(self.api.sent, [])
        await self.send("/done 1", OWNER)
        self.assertIn("Сначала", self.texts(OWNER)[-1])
        await self.send("/status")
        self.assertIn("ожидает", self.texts()[-1])
