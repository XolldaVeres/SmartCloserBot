"""One SQLite file per bot. No open connection is shared between calls."""

import math
import os
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

MAX_PAGE = 1_000_000
MAX_TRIES = 4
RETRY_DELAYS = (10, 60, 300)
LEASE = 60
UNKNOWN = "(нет данных)"
DIRECT = "(без метки)"


@dataclass(frozen=True)
class Claim:
    lead: sqlite3.Row
    token: str
    attempt: int


class SubmissionConflict(ValueError):
    """The same message key already describes different submitted data."""


def offset(page: int) -> int:
    if not 1 <= page <= MAX_PAGE:
        raise ValueError("Invalid page")
    return (page - 1) * 10


class Store:
    def __init__(self, path: str | Path, clock=time.time):
        if str(path) in ("", ":memory:") or str(path).startswith("file:"):
            raise ValueError("A local SQLite file is required")
        self.path = path
        self.clock = clock

    @contextmanager
    def _transaction(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db

    def initialize(self, owner_id: int, *, bot_id: int):
        """Upgrade the original schema atomically. Do not send legacy leads."""
        if owner_id <= 0 or bot_id <= 0:
            raise ValueError("A private owner account is required")
        os.close(os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600))
        with self._transaction(write=True) as db:
            tables = {
                r[0]
                for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if tables:
                required = {"id", "user_id", "name", "contact", "created_at"}
                if not required <= {
                    r[1] for r in db.execute("PRAGMA table_info(leads)")
                }:
                    raise ValueError("Not a SmartCloser database")
            db.execute("""CREATE TABLE IF NOT EXISTS notification_owner (
                          id INTEGER PRIMARY KEY CHECK(id=1), owner_id INTEGER NOT NULL,
                          bot_id INTEGER NOT NULL, paused_until INTEGER NOT NULL DEFAULT 0)""")
            db.execute(
                "INSERT OR IGNORE INTO notification_owner(id,owner_id,bot_id) VALUES(1, ?,?)",
                (owner_id, bot_id),
            )
            identity = db.execute(
                "SELECT owner_id,bot_id FROM notification_owner"
            ).fetchone()
            if tuple(identity) != (owner_id, bot_id):
                raise ValueError("Database belongs to a different bot or owner")

            db.execute("""CREATE TABLE IF NOT EXISTS users (
                          user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, joined_at TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
                          event TEXT, created_at TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS leads (
                          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
                          name TEXT, contact TEXT, created_at TEXT)""")
            columns = {row["name"] for row in db.execute("PRAGMA table_info(leads)")}
            if "message_id" not in columns:
                db.execute("ALTER TABLE leads ADD COLUMN message_id INTEGER")
            if "source" not in columns:
                db.execute("ALTER TABLE leads ADD COLUMN source TEXT")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS lead_message
                          ON leads(user_id, message_id) WHERE message_id IS NOT NULL""")
            db.execute("""CREATE TABLE IF NOT EXISTS first_starts (
                          user_id INTEGER PRIMARY KEY, source TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS notifications (
                          lead_id INTEGER PRIMARY KEY REFERENCES leads(id),
                          status TEXT NOT NULL CHECK(status IN ('pending','sending','sent','dead')),
                          attempts INTEGER NOT NULL DEFAULT 0,
                          total INTEGER NOT NULL DEFAULT 0,
                          due INTEGER NOT NULL, lease_token TEXT, error TEXT, sent_at INTEGER)""")
            db.execute("""CREATE INDEX IF NOT EXISTS available
                          ON notifications(status, due)""")

            db.execute("""CREATE TABLE IF NOT EXISTS lead_actions (
                          id INTEGER PRIMARY KEY,
                          lead_id INTEGER NOT NULL REFERENCES leads(id),
                          event TEXT NOT NULL CHECK(event IN ('take','done')),
                          changed_at TEXT NOT NULL, UNIQUE(lead_id,event))""")

    @staticmethod
    def _check_owner(db, actor):
        if db.execute("SELECT owner_id FROM notification_owner WHERE id=1").fetchone()[0] != actor:
            raise PermissionError("Owner access required")

    def progress(self, actor: int, lead_id: int, event: str) -> bool:
        """Append one valid step. Notification transport is independent of follow-up."""
        if event not in {"take", "done"}:
            raise ValueError("Invalid lead event")
        with self._transaction(write=True) as db:
            self._check_owner(db, actor)
            if not db.execute("SELECT 1 FROM notifications WHERE lead_id=?", (lead_id,)).fetchone():
                return False
            events = {r[0] for r in db.execute(
                "SELECT event FROM lead_actions WHERE lead_id=?", (lead_id,)
            )}
            if events != (set() if event == "take" else {"take"}):
                return False
            db.execute("INSERT INTO lead_actions(lead_id,event,changed_at) VALUES(?,?,?)",
                       (lead_id, event, self._timestamp()))
            return True

    def inbox(self, actor: int, page: int = 1):
        with self._transaction() as db:
            self._check_owner(db, actor)
            return db.execute("""
                SELECT l.id,l.created_at,
                       CASE WHEN a.id IS NULL THEN 'new' ELSE 'taken' END stage
                FROM leads l JOIN notifications n ON n.lead_id=l.id
                LEFT JOIN lead_actions a ON a.lead_id=l.id AND a.event='take'
                WHERE NOT EXISTS (SELECT 1 FROM lead_actions d
                                  WHERE d.lead_id=l.id AND d.event='done')
                ORDER BY l.id LIMIT 10 OFFSET ?
            """, (offset(page),)).fetchall()

    def _timestamp(self) -> str:
        return datetime.fromtimestamp(self.clock(), UTC).isoformat(timespec="seconds")

    def event(self, user_id: int, kind: str, source: str = DIRECT):
        with self._transaction(write=True) as db:
            ts = self._timestamp()
            db.execute(
                "INSERT OR IGNORE INTO users (user_id,joined_at) VALUES (?,?)",
                (user_id, ts),
            )
            db.execute(
                "INSERT INTO events(user_id,event,created_at) VALUES (?,?,?)",
                (user_id, kind, ts),
            )
            if kind == "start":
                db.execute(
                    "INSERT OR IGNORE INTO first_starts VALUES (?,?)", (user_id, source)
                )

    def submit(
        self, user_id: int, message_id: int, name: str, contact: str,
        *, recover_existing: bool = False,
    ) -> int:
        """One form attempt keeps one operation key across ambiguous outcomes.

        Only the trusted pending-form handler opts into recovering a prior
        committed contact. The default still rejects conflicting replays.
        """
        if user_id <= 0 or message_id <= 0:
            raise ValueError("Missing private Telegram message identifier")
        with self._transaction(write=True) as db:
            previous = db.execute(
                "SELECT id, name, contact FROM leads WHERE user_id=? AND message_id=?",
                (user_id, message_id),
            ).fetchone()
            if previous:
                if previous["name"] != name or (previous["contact"] != contact and not recover_existing):
                    raise SubmissionConflict
                return previous["id"]

            start = db.execute(
                "SELECT source FROM first_starts WHERE user_id=?", (user_id,)
            ).fetchone()
            lead_id = db.execute(
                """INSERT INTO leads (user_id,message_id,name,contact,created_at,source)
                   VALUES (?,?,?,?,?,?)""",
                (
                    user_id,
                    message_id,
                    name,
                    contact,
                    self._timestamp(),
                    start[0] if start else UNKNOWN,
                ),
            ).lastrowid
            db.execute(
                "INSERT INTO notifications(lead_id,status,due) VALUES (?,'pending',?)",
                (lead_id, int(self.clock())),
            )
            return lead_id

    def claim(self, lead_id: int | None = None) -> Claim | None:
        """Select and lease one ready item. Network I/O is outside this transaction."""
        with self._transaction(write=True) as db:
            now = int(self.clock())
            # Crashed workers must not cause infinitely many attempts.
            db.execute(
                """UPDATE notifications SET status='dead', lease_token=NULL, error='LeaseExpired'
                          WHERE status='sending' AND due<=? AND attempts>=?""",
                (now, MAX_TRIES),
            )
            if (
                db.execute("SELECT paused_until FROM notification_owner").fetchone()[0]
                > now
            ):
                return None
            row = db.execute(
                """SELECT n.attempts, l.* FROM notifications n JOIN leads l ON l.id=n.lead_id
                   WHERE n.status IN ('pending','sending') AND n.due<=?
                     AND (? IS NULL OR n.lead_id=?) ORDER BY n.due, n.lead_id LIMIT 1""",
                (now, lead_id, lead_id),
            ).fetchone()
            if not row:
                return None
            token = uuid.uuid4().hex
            db.execute(
                """UPDATE notifications SET status='sending', attempts=attempts+1,
                          total=total+1, due=?, lease_token=? WHERE lead_id=?""",
                (now + LEASE, token, row["id"]),
            )
            return Claim(row, token, row["attempts"] + 1)

    def finish(self, claim: Claim, *, error: str | None = None, retry_after=0) -> bool:
        """A late worker cannot overwrite another worker's result."""
        with self._transaction(write=True) as db:
            now = int(self.clock())
            due = now
            status = "sent"
            if error is not None:
                if claim.attempt >= MAX_TRIES:
                    status = "dead"
                else:
                    status = "pending"
                    due = math.ceil(
                        self.clock() + max(RETRY_DELAYS[claim.attempt - 1], retry_after)
                    )
            updated = db.execute(
                """UPDATE notifications SET status=?, due=?, lease_token=NULL, error=?, sent_at=?
                   WHERE lead_id=? AND status='sending' AND lease_token=?""",
                (
                    status,
                    due,
                    error,
                    now if status == "sent" else None,
                    claim.lead["id"],
                    claim.token,
                ),
            )
            if updated.rowcount and retry_after > 0:
                db.execute(
                    "UPDATE notification_owner SET paused_until=MAX(paused_until,?)",
                    (math.ceil(self.clock() + retry_after),),
                )
            return updated.rowcount == 1

    def requeue(self, lead_id: int) -> bool:
        with self._transaction(write=True) as db:
            return (
                db.execute(
                    """UPDATE notifications SET status='pending', attempts=0, due=?, error=NULL
                   WHERE lead_id=? AND status='dead'""",
                    (int(self.clock()), lead_id),
                ).rowcount
                == 1
            )

    def notification(self, lead_id: int):
        with self._transaction() as db:
            return db.execute(
                "SELECT * FROM notifications WHERE lead_id=?", (lead_id,)
            ).fetchone()

    def lead(self, lead_id: int):
        with self._transaction() as db:
            return db.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()

    def paused_until(self):
        with self._transaction() as db:
            until = db.execute(
                "SELECT paused_until FROM notification_owner"
            ).fetchone()[0]
            return until if until > self.clock() else None

    def queue(self, page: int = 1):
        with self._transaction() as db:
            counts = dict(
                db.execute("SELECT status, COUNT(*) FROM notifications GROUP BY status")
            )
            rows = db.execute(
                """SELECT * FROM notifications WHERE status != 'sent'
                   ORDER BY status='dead' DESC, due, lead_id LIMIT 10 OFFSET ?""",
                (offset(page),),
            ).fetchall()
            return counts, rows

    def stats(self, owner_id: int, page: int = 1):
        """Exclude owner from analytics. Keep leads without attribution in a separate bucket."""
        with self._transaction() as db:
            totals = db.execute(
                """SELECT (SELECT COUNT(*) FROM users WHERE user_id!=:owner) AS users,
                   COUNT(DISTINCT CASE WHEN event='start' THEN user_id END) AS starts,
                   COUNT(DISTINCT CASE WHEN event='cases' THEN user_id END) AS cases,
                   COUNT(DISTINCT CASE WHEN event='lead_start' THEN user_id END) AS forms,
                   (SELECT COUNT(*) FROM leads WHERE user_id!=:owner) AS leads
                   FROM events WHERE user_id!=:owner""",
                {"owner": owner_id},
            ).fetchone()
            sources = db.execute(
                """WITH data AS (
                     SELECT source, user_id, 0 AS submitted FROM first_starts WHERE user_id!=?
                     UNION ALL
                     SELECT COALESCE(source, ?), user_id, 1 FROM leads WHERE user_id!=?
                   )
                   SELECT source, SUM(1-submitted) AS starts,
                          COUNT(DISTINCT CASE WHEN submitted=1 THEN user_id END) AS converted,
                          SUM(submitted) AS leads
                   FROM data GROUP BY source ORDER BY leads DESC, starts DESC, source
                   LIMIT 10 OFFSET ?""",
                (owner_id, UNKNOWN, owner_id, offset(page)),
            ).fetchall()
            return totals, sources

    def latest(self, user_id: int):
        with self._transaction() as db:
            return db.execute(
                """SELECT l.id, l.created_at, n.status,
                   CASE WHEN n.lead_id IS NULL THEN 'archive'
                        WHEN EXISTS(SELECT 1 FROM lead_actions WHERE lead_id=l.id AND event='done') THEN 'done'
                        WHEN EXISTS(SELECT 1 FROM lead_actions WHERE lead_id=l.id AND event='take') THEN 'taken'
                        ELSE 'new' END AS stage FROM leads l
                   LEFT JOIN notifications n ON n.lead_id=l.id
                   WHERE l.user_id=? ORDER BY l.id DESC LIMIT 1""",
                (user_id,),
            ).fetchone()
