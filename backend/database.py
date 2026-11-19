"""Transactional persistence for tasks, approvals, messages and proxy-brain events.

SQLite is the self-contained local development store. A PostgreSQL adapter is a
documented deployment milestone; DATABASE_URL must not imply SQLite is production.
"""
from __future__ import annotations
import os
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

DB_URL = os.getenv("DATABASE_URL", "sqlite:///./data/alpic.db")
def database_path() -> Path:
    url=os.getenv("DATABASE_URL", DB_URL)
    if not url.startswith("sqlite:///"):
        raise RuntimeError("This starter currently requires a sqlite DATABASE_URL. PostgreSQL adapter is pending.")
    path=Path(url.removeprefix("sqlite:///"))
    if not path.is_absolute(): path=Path(__file__).resolve().parents[1]/path
    path.parent.mkdir(parents=True,exist_ok=True)
    return path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS tasks(
 id TEXT PRIMARY KEY, title TEXT NOT NULL, objective TEXT NOT NULL, assigned_to TEXT NOT NULL,
 created_by TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'Normal', status TEXT NOT NULL DEFAULT 'TODO',
 due_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, revision_count INTEGER NOT NULL DEFAULT 0,
 review_status TEXT NOT NULL DEFAULT 'NOT_REVIEWED', budget_tokens INTEGER, next_step TEXT
);
CREATE TABLE IF NOT EXISTS dependencies(task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 depends_on TEXT NOT NULL REFERENCES tasks(id), PRIMARY KEY(task_id,depends_on));
CREATE TABLE IF NOT EXISTS executions(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL REFERENCES tasks(id),
 employee_id TEXT NOT NULL, action TEXT NOT NULL, result TEXT NOT NULL, stage TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL,
 task_id TEXT, type TEXT NOT NULL, subject TEXT NOT NULL, content TEXT NOT NULL, priority TEXT NOT NULL,
 created_at TEXT NOT NULL, required_action TEXT, acknowledged INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, employee_id TEXT NOT NULL, task_id TEXT,
 reason TEXT NOT NULL, proposed_action TEXT NOT NULL, evidence TEXT NOT NULL, consequences TEXT NOT NULL,
 verdict TEXT, status TEXT NOT NULL DEFAULT 'PENDING', decision TEXT, created_at TEXT NOT NULL, decided_at TEXT);
CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT NOT NULL,
 task_id TEXT, kind TEXT NOT NULL, content TEXT NOT NULL, source TEXT, verified INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY AUTOINCREMENT, summary TEXT NOT NULL,
 decided_by TEXT NOT NULL, scope TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usage(id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT NOT NULL,
 task_id TEXT, model TEXT, input_tokens INTEGER, output_tokens INTEGER, cost_usd REAL, duration_ms INTEGER,
 recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL,
 action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id TEXT, detail TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_task_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_task_assignee ON tasks(assigned_to);
CREATE INDEX IF NOT EXISTS idx_messages_task ON messages(task_id);
CREATE INDEX IF NOT EXISTS idx_memory_employee ON memories(employee_id,created_at);
"""

class ClosingConnection(sqlite3.Connection):
    """SQLite's context manager commits but does not close; close every read connection."""
    def __exit__(self, exc_type, exc, traceback):
        try:
            return super().__exit__(exc_type, exc, traceback)
        finally:
            self.close()

def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(database_path(), timeout=10, check_same_thread=False, factory=ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def initialize() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)

@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
