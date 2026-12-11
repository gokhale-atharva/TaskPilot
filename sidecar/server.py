import asyncio
import hmac
import json
import os
import secrets
import sqlite3
import sys
from pathlib import Path
from websockets.asyncio.server import serve
from . import engine, library

DATA = Path(os.environ.get("TASKPILOT_DATA", Path.home() / "TaskPilot"))
from .tasks import Tasks
TASKS = Tasks()
TOKEN = secrets.token_urlsafe(32)


def db():
    DATA.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATA / "taskpilot.sqlite3")
    connection.execute("CREATE TABLE IF NOT EXISTS config (id INTEGER PRIMARY KEY CHECK (id=1), value TEXT NOT NULL)")
    library.setup(connection)
    return connection


def roles():
    with db() as con:
        row = con.execute("SELECT value FROM config WHERE id=1").fetchone()
    return json.loads(row[0]) if row else {}


def status():
    hw = engine.hardware()
    try:
        installed = next(engine.request("tags", timeout=2))["models"]
        online = True
    except (OSError, ValueError, KeyError, StopIteration):
        online, installed = False, []
    return dict(hardware=hw, profiles=engine.PROFILES, online=online, installed=[
        {"name": m["name"], "size": m.get("size", 0)} for m in installed], roles=roles())


async def dispatch(op, args, progress):
    if op == "status":
        return await asyncio.to_thread(status)
    if op == "configure":
        selected = args["roles"]
        if set(selected) != engine.ROLES:
            raise ValueError("Select all three roles.")
        for role, name in selected.items():
            info = await asyncio.to_thread(engine.local_manifest, name)
            if role == "vision" and "vision" not in info.get("capabilities", []):
                raise ValueError("Select a vision-capable executor.")
        with db() as con:
            con.execute("INSERT OR REPLACE INTO config VALUES(1, ?)", (json.dumps(selected),))
        return {"saved": True}
    if op == "pull":
        name = engine.model_tag(args["name"])
        loop = asyncio.get_running_loop()
        def pull():
            finished = False
            for item in engine.request("pull", {"model": name, "stream": True}, timeout=600):
                finished = item.get("status") == "success"
                percent = round(100 * item.get("completed", 0) / max(item.get("total", 1), 1))
                asyncio.run_coroutine_threadsafe(progress({"name": name, "percent": percent, "status":item.get("status","")[:100]}), loop).result(5)
            if not finished:
                raise ValueError("Download interrupted. Retry to resume.")
        await asyncio.to_thread(pull)
        return {"pulled": name}
    with db() as con:
        config=library.settings(con)
        if op=="settings":return config
        if op=="saveSettings":
            if TASKS.state in {"opening","awaiting","running","paused"}:
                raise ValueError("Stop the active run before changing allowed locations.")
            library.save_settings(con,args)
            return {"saved":True}
        if op in {"history","recipes"}:return library.entries(con,op)
    if op=="removeModel":
        if args.get("confirmed") is not True:raise ValueError("Confirm model removal.")
        name=engine.model_tag(args["name"])
        if name in roles().values():raise ValueError("Assign another model to this role before removing it.")
        await asyncio.to_thread(lambda:list(engine.request("delete",{"model":name})))
        return {"removed":True}
    return await TASKS.call(op, args, roles(), config["domains"])


async def handle(ws):
    try:
        first = json.loads(await asyncio.wait_for(ws.recv(), 3))
        if not hmac.compare_digest(first.get("token",""), TOKEN):
            await ws.close(1008)
            return
        async for raw in ws:
            msg = json.loads(raw)
            ident = msg["id"]
            async def progress(event):
                await ws.send(json.dumps({"id": ident, "progress": event}))
            try:
                result = await dispatch(msg["op"], msg.get("args", {}), progress)
                await ws.send(json.dumps({"id":ident,"result":result}))
            except Exception as exc:
                message = str(exc) if type(exc) is ValueError else "Operation failed. Check the local engine and retry."
                await ws.send(json.dumps({"id":ident, "error":message}))
    except (ValueError, TypeError, KeyError, TimeoutError, AttributeError):
        await ws.close(1008)


async def main():
    from .job import own_job
    process_job=own_job()
    async with serve(handle, "127.0.0.1", 0, origins=[None], max_size=2**20, compression=None) as server:
        print(json.dumps({"port":server.sockets[0].getsockname()[1], "token":TOKEN}), flush=True)
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())

