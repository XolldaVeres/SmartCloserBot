"""Check the lead form offline. Python 3.10+, standard library only."""
import asyncio
import inspect
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parent


def load_bot(source, work):
    """Run the entire module with no real token, polling, .env or aiogram."""
    def handler(_):
        return lambda func: func

    router = NS(callback_query=handler, message=handler)
    modules = {
        "logging": Mock(),
        "dotenv": NS(load_dotenv=Mock()),
        "aiogram": NS(Bot=lambda **kw: NS(send_message=AsyncMock()), Dispatcher=Mock(),
                      F=NS(data=""), Router=lambda: router),
        "aiogram.types": NS(Message=object, CallbackQuery=object, FSInputFile=object,
                            InlineKeyboardMarkup=NS, InlineKeyboardButton=NS),
        "aiogram.enums": NS(ParseMode=NS(HTML="HTML")),
        "aiogram.filters": NS(Command=Mock()),
        "aiogram.fsm.state": NS(State=object, StatesGroup=object),
        "aiogram.fsm.context": NS(FSMContext=object),
        "aiogram.fsm.storage.memory": NS(MemoryStorage=Mock(), SimpleEventIsolation=Mock()),
        "aiogram.client.default": NS(DefaultBotProperties=Mock()),
        "aiogram.utils.media_group": NS(MediaGroupBuilder=Mock()),
    }
    filename = str(work / "main.py")
    scope = {"__name__": "isolated_source", "__file__": filename}
    with patch.dict(sys.modules, modules), patch.dict(
        os.environ, {"TOKEN": "local-test", "OWNER_ID": "7"}, clear=True
    ):
        exec(compile(source, filename, "exec"), scope)
    return scope


class Form:
    def __init__(self):
        self.step = None
        self.data = {}

    async def set_state(self, step):
        self.step = step

    async def get_data(self):
        return self.data.copy()

    async def update_data(self, **items):
        self.data.update(items)

    async def clear(self):
        self.step = None
        self.data.clear()


async def scenario(source, case, work):
    mod = load_bot(source, work)
    form = Form()
    user = NS(id=42, first_name="Тест", username="test")
    msg = NS(from_user=user, chat=NS(type="private"), answer=AsyncMock())
    call = NS(from_user=user, message=msg)
    send = mod["bot"].send_message
    steps = mod["LeadForm"]
    name = "Тест <A&B>" if case == "html" else "Тест"
    contact = "@example"

    async def enter(text):
        # This is a minimal state switch, not aiogram routing.
        msg.text = text
        if form.step is steps.name:
            await mod["lead_name"](msg, form)
        elif form.step is steps.contact:
            await mod["lead_contact"](msg, form)

    async def cancel():
        callback = mod["back_home"]
        if "state" in inspect.signature(callback).parameters:
            await callback(call, form)
        else:
            await callback(call)

    def sql(statement):
        con = sqlite3.connect(mod["DB_PATH"])
        try:
            rows = con.execute(statement).fetchall()
            con.commit()
            return rows
        finally:
            con.close()

    def observe():
        rows = sql("SELECT user_id, name, contact FROM leads ORDER BY id")
        reply = msg.answer.await_args.args[0]
        state = "name" if form.step is steps.name else "contact" if form.step is steps.contact else "-"
        return dict(rows=rows, reply=reply.splitlines()[0], notifications=send.await_count,
                    step=state, data=form.data.copy())

    await mod["leave_request"](call, form)
    if case == "cancel_name":
        await cancel()
        status = observe()
        return form.step is None and not form.data and not status["rows"], [status]
    await enter(name)
    if case == "cancel_contact":
        await cancel()
        await enter("Сообщение после отмены")
        status = observe()
        return form.step is None and not form.data and not status["rows"] and not send.await_count, [status]

    if case == "owner_error":
        send.side_effect = OSError("simulated owner notification failure")
    if case == "no_owner":
        mod["OWNER_ID"] = 0
    if case == "client_error":
        msg.answer.side_effect = OSError("simulated client reply failure")

    history = []
    if case in {"db_error", "retry", "retry_twice", "replace", "cancel_error", "restart"}:
        sql("CREATE TRIGGER stop_write BEFORE INSERT ON leads BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        await enter(contact)
        first = observe()
        history.append(first)
        stayed = (form.step is steps.contact and not first["rows"] and not send.await_count
                  and first["data"] == {"name": name, "pending_contact": contact}
                  and "Не удалось сохранить" in first["reply"] and "/retry" in first["reply"])
        if case == "db_error":
            return stayed, history
        sql("DROP TRIGGER stop_write")
        if case == "cancel_error":
            await cancel()
            await enter("Сообщение после отмены")
            history.append(observe())
            return stayed and form.step is None and not form.data and not history[-1]["rows"], history
        if case == "restart":
            await mod["leave_request"](call, form)
            await enter("Другое имя")
            await enter("/retry")
            history.append(observe())
            return (stayed and form.step is steps.contact and form.data == {"name": "Другое имя"}
                    and not history[-1]["rows"] and not send.await_count), history
        if case == "replace":
            contact = "@updated"
            await enter(contact)
        else:
            await enter("/retry")
            if case == "retry_twice":
                await enter("/retry")
        if not stayed:
            return False, history + [observe()]
    elif case == "client_error":
        try:
            await enter(contact)
        except OSError:
            pass
        else:
            raise RuntimeError("The simulated client failure was not observed")
        msg.answer.side_effect = None
        await enter(contact)
    else:
        await enter(" " if case == "blank" else contact)

    result = observe()
    history.append(result)
    if case == "blank":
        return (not result["rows"] and not send.await_count and form.step is steps.contact
                and "Нужен контакт" in result["reply"]), history
    valid = (result["rows"] == [(user.id, name, contact)] and form.step is None and not form.data
             and send.await_count == (0 if case == "no_owner" else 1))
    if case != "client_error":
        valid &= "Заявка сохранена" in result["reply"]
    else:
        result["reply"] = "Искусственная ошибка ответа клиенту"
    if case in {"owner_error", "no_owner"}:
        valid &= "не подтверждена" in result["reply"]
    if case == "html":
        valid &= "&lt;A&amp;B&gt;" in send.await_args.args[1]
    return valid, history


async def main():
    source = (ROOT.parent / "main.py").read_bytes()
    failures = []
    cases = ("normal", "blank", "db_error", "retry", "retry_twice", "replace",
             "cancel_name", "cancel_contact", "cancel_error", "restart",
             "owner_error", "no_owner", "html", "client_error")
    for case in cases:
        with tempfile.TemporaryDirectory() as wd:
            passed, steps = await scenario(source, case, Path(wd))
        print(f"{'PASS' if passed else 'FAIL'} {case}")
        if not passed:
            failures.append(case)
            print(json.dumps(steps, ensure_ascii=False, indent=2))
    print(f"{len(cases)-len(failures)}/{len(cases)}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
