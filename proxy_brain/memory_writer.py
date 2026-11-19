"""Append-only continuity event writer; source and verification are explicit."""
from backend.database import transaction
from datetime import datetime,timezone

def record(employee_id: str, kind: str, content: str, task_id: str|None=None, source: str|None=None, verified: bool=False) -> int:
    with transaction() as db:
        cur=db.execute("INSERT INTO memories(employee_id,task_id,kind,content,source,verified,created_at) VALUES(?,?,?,?,?,?,?)",(employee_id,task_id,kind,content,source,int(verified),datetime.now(timezone.utc).isoformat()))
        return int(cur.lastrowid)
