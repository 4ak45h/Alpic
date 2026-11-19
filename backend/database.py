"""Transactional persistence for tasks, approvals, messages and proxy-brain events.

SQLite is the self-contained local development store. A PostgreSQL adapter is a
documented deployment milestone; DATABASE_URL must not imply SQLite is production.
"""
from __future__ import annotations
import os
from contextlib import contextmanager
from datetime import datetime, timezone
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
CREATE TABLE IF NOT EXISTS employees(
 id TEXT PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, position TEXT NOT NULL,
 department TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'IDLE', active INTEGER NOT NULL DEFAULT 1,
 color TEXT NOT NULL, description TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS employee_instructions(
 id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT NOT NULL REFERENCES employees(id),
 version INTEGER NOT NULL, system_prompt TEXT NOT NULL, updated_by TEXT NOT NULL,
 updated_at TEXT NOT NULL, UNIQUE(employee_id,version));
CREATE TABLE IF NOT EXISTS tasks(
 id TEXT PRIMARY KEY, title TEXT NOT NULL, objective TEXT NOT NULL, assigned_to TEXT NOT NULL,
 created_by TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'Normal', status TEXT NOT NULL DEFAULT 'TODO',
 due_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, revision_count INTEGER NOT NULL DEFAULT 0,
 review_status TEXT NOT NULL DEFAULT 'NOT_REVIEWED', budget_tokens INTEGER, next_step TEXT,
 review_of TEXT REFERENCES tasks(id), revision_of TEXT REFERENCES tasks(id)
);
CREATE TABLE IF NOT EXISTS dependencies(task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 depends_on TEXT NOT NULL REFERENCES tasks(id), PRIMARY KEY(task_id,depends_on));
CREATE TABLE IF NOT EXISTS executions(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL REFERENCES tasks(id),
 employee_id TEXT NOT NULL, action TEXT NOT NULL, result TEXT NOT NULL, stage TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL REFERENCES tasks(id),
 reviewer_id TEXT NOT NULL, verdict TEXT NOT NULL, feedback TEXT NOT NULL, revision_round INTEGER NOT NULL,
 created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL REFERENCES tasks(id),
 employee_id TEXT NOT NULL, review_id INTEGER NOT NULL REFERENCES reviews(id), revision_round INTEGER NOT NULL,
 status TEXT NOT NULL, deliverable TEXT, created_at TEXT NOT NULL);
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
 task_id TEXT, model TEXT, input_tokens INTEGER, output_tokens INTEGER, cached_tokens INTEGER, cost_usd REAL, duration_ms INTEGER,
 recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tool_executions(id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT NOT NULL,
 task_id TEXT, tool_name TEXT NOT NULL, input_summary TEXT NOT NULL, status TEXT NOT NULL,
 result_summary TEXT, started_at TEXT NOT NULL, finished_at TEXT);
CREATE TABLE IF NOT EXISTS knowledge_documents(id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT NOT NULL,
 task_id TEXT, title TEXT NOT NULL, uri TEXT NOT NULL, content_type TEXT, source TEXT, verified INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL);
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
        # Keep the canonical directory mirrored in relational storage. EMP 002 is
        # represented as inactive and has no prompt or execution identity.
        from .registry import EMPLOYEES
        stamp=datetime.now(timezone.utc).isoformat()
        for employee in EMPLOYEES:
            active=int(employee["id"]!="EMP 002")
            conn.execute("INSERT INTO employees(id,slug,name,position,department,status,active,color,description) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET slug=excluded.slug,name=excluded.name,position=excluded.position,department=excluded.department,active=excluded.active,color=excluded.color,description=excluded.description",(employee["id"],employee["slug"],employee["name"],employee["position"],employee["department"],employee["status"],active,employee["color"],employee["description"]))
            if active:
                from pathlib import Path
                prompt_path=Path(__file__).resolve().parents[1]/"agents"/employee["slug"]/"system_prompt.md"
                prompt=prompt_path.read_text(encoding="utf-8")
                present=conn.execute("SELECT id FROM employee_instructions WHERE employee_id=? ORDER BY version DESC LIMIT 1",(employee["id"],)).fetchone()
                if not present:
                    conn.execute("INSERT INTO employee_instructions(employee_id,version,system_prompt,updated_by,updated_at) VALUES(?,?,?,?,?)",(employee["id"],1,prompt,"system",stamp))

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
