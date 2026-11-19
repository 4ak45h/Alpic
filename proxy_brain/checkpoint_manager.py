"""Durable execution checkpoints; checkpoints do not assert work succeeded."""
from backend.database import transaction
from datetime import datetime,timezone

def checkpoint(task_id: str, employee_id: str, action: str, result: str, stage: str="WAITING") -> int:
    with transaction() as db:
        cur=db.execute("INSERT INTO executions(task_id,employee_id,action,result,stage,created_at) VALUES(?,?,?,?,?,?)",(task_id,employee_id,action,result,stage,datetime.now(timezone.utc).isoformat()))
        db.execute("UPDATE tasks SET next_step=?,updated_at=? WHERE id=?",(action,datetime.now(timezone.utc).isoformat(),task_id))
        return int(cur.lastrowid)
