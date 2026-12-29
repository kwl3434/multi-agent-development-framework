"""Shared run state and usage statistics in one local SQLite file. Text is redacted before it is written."""
from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import threading
import time
import uuid

from .security import redact

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, created REAL, finished REAL, workspace TEXT, goal TEXT, plan TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS tasks(run TEXT, id TEXT, status TEXT, agent TEXT, output TEXT, error TEXT, changed TEXT, reviewer TEXT,
  PRIMARY KEY(run, id));
CREATE TABLE IF NOT EXISTS attempts(n INTEGER PRIMARY KEY, run TEXT, task TEXT, role TEXT, type TEXT, agent TEXT, started REAL,
  seconds REAL, error TEXT, detail TEXT, input INTEGER, cached INTEGER, output INTEGER, cost REAL, cost_source TEXT);
"""


class Store:
    def __init__(self, folder):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "state.db"
        if os.name != "nt":
            folder.chmod(0o700)
            path.touch(mode=0o600, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False, timeout=30)
        self.db.row_factory = sqlite3.Row
        with self.lock, self.db:
            self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def _do(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args).fetchall()

    def new_run(self, plan, workspace):
        rid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        self._do("INSERT INTO runs VALUES(?,?,NULL,?,?,?,'running')",
                 (rid, time.time(), str(workspace), redact(plan.goal), redact(plan.to_json())))
        for t in plan.tasks:
            self.set_task(rid, t.id, "pending")
        return rid

    def set_run(self, rid, status):
        self._do("UPDATE runs SET status=?, finished=? WHERE id=?", (status, None if status == "running" else time.time(), rid))

    def set_task(self, rid, tid, status, agent="", output="", error="", changed="", reviewer=""):
        self._do("INSERT OR REPLACE INTO tasks VALUES(?,?,?,?,?,?,?,?)",
                 (rid, tid, status, agent, redact(output), redact(error), changed, reviewer))

    def add_attempt(self, rid, tid, role, kind, agent, started, r):
        self._do("INSERT INTO attempts(run,task,role,type,agent,started,seconds,error,detail,input,cached,output,cost,cost_source)"
                 " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (rid, tid, role, kind, agent, started, r.seconds, r.error, redact(r.detail[-2000:]), r.input_tokens,
                  r.cached_tokens, r.output_tokens, r.cost, r.cost_source))

    def note(self, rid, tid, text):
        """Say why a finished answer was not accepted. The call itself succeeded, so `error` stays empty."""
        self._do("UPDATE attempts SET detail=? WHERE n=(SELECT MAX(n) FROM attempts WHERE run=? AND task=? AND role='work')",
                 (redact(text), rid, tid))

    def run(self, rid):
        rows = self._do("SELECT * FROM runs WHERE id=?", (rid,))
        return rows[0] if rows else None

    def runs(self, limit=20):
        return self._do("SELECT * FROM runs ORDER BY created DESC LIMIT ?", (limit,))

    def tasks(self, rid):
        return {r["id"]: r for r in self._do("SELECT * FROM tasks WHERE run=?", (rid,))}

    def attempts(self, rid):
        return self._do("SELECT * FROM attempts WHERE run=? ORDER BY n", (rid,))

    def stats(self, days=30, run=None):
        where, arg = ("run=?", run) if run else ("started>=?", time.time() - days * 86400)
        return self._do(f"""SELECT agent, COUNT(*) calls, SUM(error='') ok, SUM(seconds) seconds, SUM(input) input,
            SUM(cached) cached, SUM(output) output,
            SUM(CASE WHEN cost_source='reported' THEN cost END) reported,
            SUM(CASE WHEN cost_source='estimated' THEN cost END) estimated,
            SUM(cost_source='unknown' AND input+output>0) unpriced
            FROM attempts WHERE {where} GROUP BY agent ORDER BY calls DESC""", (arg,))

    def clean(self, days):
        """Delete finished runs older than `days`. Returns how many."""
        old = [r["id"] for r in self._do("SELECT id FROM runs WHERE created<? AND status<>'running'", (time.time() - days * 86400,))]
        for rid in old:
            for table, key in (("attempts", "run"), ("tasks", "run"), ("runs", "id")):
                self._do(f"DELETE FROM {table} WHERE {key}=?", (rid,))
        return len(old)
