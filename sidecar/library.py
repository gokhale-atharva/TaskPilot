import json
import re
import os
from pathlib import Path

def setup(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS preferences (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, title TEXT NOT NULL, state TEXT NOT NULL, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS recipes (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,title TEXT NOT NULL, payload TEXT NOT NULL, trusted INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,event TEXT NOT NULL, step INTEGER NOT NULL);
    CREATE TRIGGER IF NOT EXISTS audit_keep_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'Append-only audit'); END;
    CREATE TRIGGER IF NOT EXISTS audit_keep_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'Append-only audit'); END;
    """)

def settings(con):
    row=con.execute("SELECT value FROM preferences WHERE id=1").fetchone()
    return json.loads(row[0]) if row else {"domains":["practice.taskpilot.invalid"],"folders":[]}

def save_settings(con,args):
    domains={"practice.taskpilot.invalid"}
    for host in args["domains"]:
        if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}",host):
            raise ValueError("Use a bare lowercase domain without wildcards.")
        domains.add(host)
    folders=[]
    for entry in args["folders"]:
        if os.name=="nt":
            import ctypes
            if not re.match(r"^[A-Za-z]:[\\/]",entry) or ctypes.windll.kernel32.GetDriveTypeW(entry[:2]+chr(92))!=3:
                raise ValueError("Choose a folder on a local fixed drive.")
        path=Path(entry)
        if not path.is_absolute() or ".." in path.parts:raise ValueError("Choose an absolute folder without parent traversal.")
        folders.append(str(path))
    con.execute("INSERT OR REPLACE INTO preferences VALUES (1,?)",(json.dumps({"domains":sorted(domains),"folders":folders}),))

def entries(con,tab):
    if tab=="history":
        return [dict(id=i,created=c,title=t,state=s,**json.loads(p)) for i,c,t,s,p in con.execute("SELECT id,created,title,state,payload FROM runs ORDER BY id DESC LIMIT 50")]
    return [dict(id=i,created=c,title=t,state="recipe",trusted=bool(v),**json.loads(p)) for i,c,t,p,v in con.execute("SELECT id,created,title,payload,trusted FROM recipes ORDER BY id DESC LIMIT 100")]
