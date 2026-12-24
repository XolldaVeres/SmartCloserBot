"""Bounded outbox worker. Sending is at-least-once within the retry policy."""

import asyncio
import logging
import sqlite3
from html import escape

from store import UNKNOWN, Store

LOG = logging.getLogger(__name__)


class Rejected(OSError):
    """Sanitized upstream failure. Its text never includes a user contact or token."""

    def __init__(self, kind: str, retry_after=0):
        self.kind = kind
        self.retry_after = retry_after
        super().__init__(kind)


def card(row) -> str:
    return (
        f"<b>Заявка №{row['id']}</b>\n"
        f"Имя · {escape((row['name'] or '')[:100])}\n"
        f"Контакт · {escape((row['contact'] or '')[:100])}\n"
        f"Telegram ID · <code>{escape(str(row['user_id']))}</code>\n"
        f"Первая метка · {escape(row['source'] or UNKNOWN)}\n"
        f"Дата · {escape(row['created_at'] or '—')}"
    )


async def deliver(
    store: Store, send, owner_id: int, lead_id: int | None = None
) -> bool:
    """Return whether work was claimed. A send failure is different from an empty queue."""
    if owner_id <= 0:
        return False
    claim = await asyncio.to_thread(store.claim, lead_id)
    if claim is None:
        return False
    try:
        await asyncio.wait_for(send(owner_id, card(claim.lead)), timeout=8)
    except OSError as exc:
        # Keep the error class only. Telegram exception text can carry personal data.
        kind = exc.kind if isinstance(exc, Rejected) else type(exc).__name__
        delay = getattr(exc, "retry_after", 0)
        LOG.warning("owner notification #%s failed (%s)", claim.lead["id"], kind)
        await asyncio.to_thread(
            store.finish,
            claim,
            error=kind,
            retry_after=delay if isinstance(delay, int) else 0,
        )
    else:
        await asyncio.to_thread(store.finish, claim)
    return True


async def worker(store: Store, send, owner_id: int):
    while True:
        try:
            claimed = await deliver(store, send, owner_id)
        except sqlite3.Error as exc:
            LOG.warning("notification database unavailable (%s)", type(exc).__name__)
            claimed = False
        await asyncio.sleep(1 if claimed else 3)
