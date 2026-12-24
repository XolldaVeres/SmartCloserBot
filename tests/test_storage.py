"""Public invariants against real SQLite connections. No .env or network."""

import asyncio
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock

from delivery import deliver
from store import LEASE, MAX_TRIES, RETRY_DELAYS, UNKNOWN, Store, SubmissionConflict

OWNER = 7


class Fixture:
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite"
        self.now = 1_800_000_000
        self.db = self.restart()

    def restart(self):
        store = Store(self.path, lambda: self.now)
        store.initialize(OWNER, bot_id=101)
        return store

    def execute(self, script):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript(script)

    def save(self):
        return self.db.submit(101, 42, "Тест", "@example")


class Storage(Fixture, unittest.TestCase):
    def test_reject_foreign_database_before_creating_tables(self):
        other = self.path.with_name("another.db")
        with closing(sqlite3.connect(other)) as db:
            db.execute("CREATE TABLE visits(id INTEGER)")
            with self.assertRaises(ValueError):
                Store(other).initialize(OWNER, bot_id=101)
            self.assertEqual(
                db.execute("SELECT name FROM sqlite_master").fetchall(), [("visits",)]
            )

    def test_fail_fast_on_volatile_or_wrong_schema(self):
        with self.assertRaises(ValueError):
            Store(":memory:").initialize(OWNER, bot_id=101)
        other = self.path.with_name("wrong.db")
        with closing(sqlite3.connect(other)) as db:
            db.execute("CREATE TABLE leads(id INTEGER PRIMARY KEY, address TEXT)")
            with self.assertRaises(ValueError):
                Store(other).initialize(OWNER, bot_id=101)
            self.assertEqual(
                [x[1] for x in db.execute("PRAGMA table_info(leads)")],
                ["id", "address"],
            )

    def test_outbox_failure_rolls_back_lead(self):
        self.execute("""
             CREATE TRIGGER reject BEFORE INSERT ON notifications
             BEGIN SELECT RAISE(ABORT, 'outbox unavailable'); END;
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.save()
        self.assertIsNone(self.db.latest(101))
        self.assertEqual(self.db.queue(), ({}, []))
        self.execute("DROP TRIGGER reject")
        self.save()
        self.assertEqual(self.db.queue()[0], {"pending": 1})

    def test_simultaneous_replays_and_claims(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            ids = list(pool.map(lambda _: self.save(), range(16)))
            claims = list(pool.map(lambda _: self.db.claim(), range(16)))
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(sum(bool(x) for x in claims), 1)
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(self.db.queue()[0], {"sending": 1})

    def test_message_id_is_scoped_to_private_peer(self):
        first = self.save()
        second = self.db.submit(102, 42, "Тест", "@example")
        third = self.db.submit(101, 43, "Тест", "@example")
        self.assertEqual(len({first, second, third}), 3)
        with self.assertRaises(SubmissionConflict):
            self.db.submit(101, 42, "Подмена", "@someone")
        self.assertEqual(self.db.lead(first)["name"], "Тест")

    def test_stale_claim_cannot_overwrite_new_claim(self):
        lead_id = self.save()
        old = self.db.claim()
        self.now += LEASE - 1
        self.assertIsNone(self.db.claim())
        self.now += 1
        second = self.restart()
        new = second.claim()
        self.assertNotEqual(old.token, new.token)
        self.assertFalse(self.db.finish(old))
        self.assertEqual(second.notification(lead_id)["status"], "sending")
        self.assertTrue(second.finish(new))
        self.assertFalse(self.db.finish(old, error="late"))
        self.assertEqual(self.db.notification(lead_id)["status"], "sent")

    def test_four_crashes_then_manual_recovery(self):
        lead_id = self.save()
        for attempt in range(1, MAX_TRIES + 1):
            claim = self.restart().claim()
            self.assertEqual(claim.attempt, attempt)
            self.now += LEASE
        self.assertIsNone(self.restart().claim())
        row = self.db.notification(lead_id)
        self.assertEqual((row["status"], row["error"]), ("dead", "LeaseExpired"))
        self.assertTrue(self.db.requeue(lead_id))
        self.assertFalse(self.db.requeue(lead_id))
        claim = self.db.claim()
        self.assertEqual(claim.attempt, 1)
        self.assertEqual(self.db.notification(lead_id)["total"], MAX_TRIES + 1)
        self.db.finish(claim)
        self.assertFalse(self.db.requeue(lead_id))

    def test_upgrade_twice_does_not_notify_about_legacy_leads(self):
        self.path.unlink()
        self.execute("""
            CREATE TABLE leads (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
                name TEXT, contact TEXT, created_at TEXT);
            INSERT INTO leads VALUES (4,101,'Старое имя','@legacy','2025-01-01 11:00');
        """)
        self.restart()
        db = self.restart()
        self.assertEqual(db.lead(4)["name"], "Старое имя")
        self.assertEqual(db.stats(OWNER)[1][0]["source"], UNKNOWN)
        self.assertIsNone(db.claim())
        self.assertEqual(self.save(), 5)
        self.assertEqual(db.claim().lead["id"], 5)

    def test_another_bot_cannot_claim_leads_under_same_owner(self):
        pending = self.save()
        with self.assertRaises(ValueError):
            Store(self.path).initialize(OWNER, bot_id=102)
        self.assertEqual(self.restart().claim().lead["id"], pending)

    def test_owner_switch_does_not_drain_original_queue(self):
        pending = self.save()
        with self.assertRaises(ValueError):
            Store(self.path).initialize(OWNER + 1, bot_id=101)
        self.assertEqual(self.restart().claim().lead["id"], pending)

    def test_first_start_user_vs_lead_counts_and_pagination(self):
        for uid in range(100, 111):
            self.db.event(uid, "start", f"post_{uid}")
        self.db.event(101, "start", "replacement")
        self.db.event(OWNER, "start", "secret")
        self.save()
        self.db.submit(101, 43, "Тест", "@example")
        self.db.submit(OWNER, 43, "Админ", "@owner")
        totals, rows = self.db.stats(OWNER)
        self.assertEqual((totals["starts"], totals["leads"]), (11, 2))
        self.assertEqual(len(rows), 10)
        self.assertEqual(tuple(rows[0]), ("post_101", 1, 1, 2))
        self.assertEqual(len(self.db.stats(OWNER, 2)[1]), 1)
        self.assertEqual(self.db.queue()[0], {"pending": 3})


class Delivery(Fixture, unittest.IsolatedAsyncioTestCase):
    async def test_send_restart_retry_and_skip_already_sent(self):
        lead_id = self.save()
        sender = AsyncMock(side_effect=[OSError("sensitive"), None])
        with self.assertLogs("delivery", level="WARNING") as logs:
            await deliver(self.db, sender, OWNER)
        self.assertNotIn("sensitive", str(logs.output))
        row = self.db.notification(lead_id)
        self.assertEqual((row["error"], row["status"]), ("OSError", "pending"))
        self.assertFalse(await deliver(self.db, sender, OWNER))
        self.now += RETRY_DELAYS[0]
        self.assertTrue(await deliver(self.restart(), sender, OWNER))
        self.assertFalse(await deliver(self.restart(), sender, OWNER))
        self.assertEqual(sender.await_count, 2)
        self.assertEqual(sender.await_args_list[0], sender.await_args_list[1])
        self.assertEqual(self.save(), lead_id)
        self.assertEqual(self.db.notification(lead_id)["status"], "sent")

    async def test_server_retry_after_outlasts_local_delay(self):
        self.save()
        error = OSError("rate limit")
        error.retry_after = 55
        sender = AsyncMock(side_effect=[error, None])
        with self.assertLogs("delivery", level="WARNING"):
            await deliver(self.db, sender, OWNER)
        self.now += 54
        self.assertFalse(await deliver(self.db, sender, OWNER))
        self.now += 1
        self.assertTrue(await deliver(self.db, sender, OWNER))

    async def test_last_attempt_is_stopped_then_requeued_explicitly(self):
        lead_id = self.save()
        sender = AsyncMock(side_effect=TimeoutError())
        with self.assertLogs("delivery", level="WARNING"):
            for delay in RETRY_DELAYS:
                self.assertTrue(await deliver(self.db, sender, OWNER))
                self.now += delay - 1
                self.assertFalse(await deliver(self.db, sender, OWNER))
                self.now += 1
            self.assertTrue(await deliver(self.db, sender, OWNER))
        self.now += 86_400
        self.assertFalse(await deliver(self.db, sender, OWNER))
        self.assertEqual(self.db.notification(lead_id)["status"], "dead")
        self.assertEqual(sender.await_count, MAX_TRIES)
        self.db.requeue(lead_id)
        sender.side_effect = None
        await deliver(self.db, sender, OWNER)
        self.assertEqual(self.db.notification(lead_id)["status"], "sent")

    async def test_cancelled_worker_lease_expires(self):
        lead_id = self.save()
        sender = AsyncMock(side_effect=asyncio.CancelledError)
        with self.assertRaises(asyncio.CancelledError):
            await deliver(self.db, sender, OWNER)
        self.assertEqual(self.db.notification(lead_id)["status"], "sending")
        self.now += LEASE
        self.assertTrue(await deliver(self.restart(), AsyncMock(), OWNER))
        self.assertEqual(self.db.notification(lead_id)["status"], "sent")

    async def test_unrecorded_success_may_repeat_notification_but_not_lead(self):
        lead_id = self.save()
        self.execute("""
             CREATE TRIGGER reject_success BEFORE UPDATE ON notifications
             WHEN NEW.status='sent'
             BEGIN SELECT RAISE(ABORT, 'crash after transport'); END;
        """)
        sender = AsyncMock()
        with self.assertRaises(sqlite3.IntegrityError):
            await deliver(self.db, sender, OWNER)
        self.assertEqual(self.db.notification(lead_id)["status"], "sending")
        self.execute("DROP TRIGGER reject_success")
        self.now += LEASE
        await deliver(self.restart(), sender, OWNER)
        self.assertEqual(sender.await_count, 2)
        self.assertEqual(self.db.stats(OWNER)[0]["leads"], 1)
        self.assertEqual(sender.await_args_list[0], sender.await_args_list[1])

    async def test_worker_recovers_after_restart_and_dispatches_pending(self):
        from delivery import worker

        lead_id = self.save()
        db = self.restart()
        seen = asyncio.Event()

        async def send(owner, text):
            self.assertEqual(owner, OWNER)
            self.assertIn(f"№{lead_id}", text)
            seen.set()

        task = asyncio.create_task(worker(db, send, OWNER))
        try:
            await asyncio.wait_for(seen.wait(), timeout=3)
            async with asyncio.timeout(3):
                while db.notification(lead_id)["status"] != "sent":
                    await asyncio.sleep(0.01)
        finally:
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

class WorkQueue(Fixture, unittest.TestCase):
    def test_only_one_take_even_under_contention(self):
        lead = self.save()
        with ThreadPoolExecutor(max_workers=8) as pool:
            changes = list(pool.map(lambda _: self.db.progress(OWNER, lead, "take"), range(24)))
        self.assertEqual(sum(changes), 1)
        self.assertFalse(self.db.progress(OWNER, lead, "take"))
        self.assertEqual(self.restart().latest(101)["stage"], "taken")
        self.assertTrue(self.db.progress(OWNER, lead, "done"))
        self.assertFalse(self.db.progress(OWNER, lead, "take"))
        self.assertEqual(self.db.inbox(OWNER), [])
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute("SELECT event FROM lead_actions ORDER BY id").fetchall(),
                             [("take",),("done",)])

    def test_foreign_actor_cannot_inspect_or_transition(self):
        lead = self.save()
        with self.assertRaises(PermissionError):
            self.db.inbox(101)
        with self.assertRaises(PermissionError):
            self.db.progress(101, lead, "take")
        self.assertEqual(self.db.inbox(OWNER)[0]["stage"],"new")

    def test_inbox_pages_oldest_first_excluding_pre_outbox_leads(self):
        self.execute("INSERT INTO leads (user_id,name) VALUES (19,'old')")
        for i in range(1,14):
            self.db.submit(20,i,"Имя","@example")
        self.assertEqual([x["id"] for x in self.db.inbox(OWNER,2)], [12,13,14])
