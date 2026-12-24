"""Offline demo of the real store and delivery code. No Telegram token or packages."""

import asyncio
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock

from delivery import deliver
from store import RETRY_DELAYS, Store

OWNER = 7
CLIENT = 42


async def run(path: Path):
    now = 1_798_000_000

    def open_store():
        db = Store(path, lambda: now)
        db.initialize(OWNER, bot_id=101)
        return db

    print("SmartCloser · тестовые данные · настоящая SQLite · Telegram имитируется")
    db = open_store()
    db.event(CLIENT, "start", "salon_A")
    db.event(CLIENT, "start", "link_B")

    def submit():
        return db.submit(CLIENT, 314, "Клиент", "@example")

    with closing(sqlite3.connect(path)) as conn:
        conn.execute("""CREATE TRIGGER broken_queue BEFORE INSERT ON notifications
                        BEGIN SELECT RAISE(ABORT,'demo'); END""")
        try:
            submit()
        except sqlite3.IntegrityError:
            assert db.latest(CLIENT) is None and not db.queue()[0]
        else:
            raise AssertionError("Ожидался отказ вставки")
        conn.execute("DROP TRIGGER broken_queue")
    print(
        "1. Запрещаем запись в очередь. SQLite откатывает транзакцию. Заявок и уведомлений нет."
    )

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(lambda _: submit(), range(16)))
    lead_id = ids[0]
    totals, sources = db.stats(OWNER)
    assert len(set(ids)) == totals["leads"] == 1
    assert tuple(sources[0]) == ("salon_A", 1, 1, 1)
    assert db.queue()[0] == {"pending": 1}
    print(
        f"2. Отправляем одно сообщение 16 раз из 8 потоков. Одна заявка №{lead_id}, одно уведомление."
    )
    print(f"3. Два входа. За заявкой сохранена первая метка {sources[0]['source']}.")

    send = AsyncMock(side_effect=[OSError("симуляция"), None])
    await deliver(db, send, OWNER)
    assert db.notification(lead_id)["status"] == "pending"
    assert db.latest(CLIENT)["id"] == lead_id
    print("4. Имитируем обрыв связи. Заявка сохранена, уведомление ждёт повтора.")

    db = open_store()
    await deliver(db, send, OWNER)
    assert send.await_count == 1
    now += RETRY_DELAYS[0]
    await asyncio.gather(*(deliver(db, send, OWNER) for _ in range(4)))
    assert send.await_count == 2 and send.await_args_list[0] == send.await_args_list[1]
    assert db.queue()[0] == {"sent": 1}
    assert db.stats(OWNER)[0]["leads"] == 1
    print(
        "5. Открываем базу заново. Через 10 тестовых секунд из 4 обработчиков отправляет один."
    )
    print(
        f"Итог · заявок 1 · попыток {send.await_count} · успешных ответов имитатора 1 · в ожидании 0"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Запустите без -O для проверки утверждений")
    logging.basicConfig(level=logging.ERROR)
    with TemporaryDirectory() as folder:
        asyncio.run(run(Path(folder) / "demo.db"))
