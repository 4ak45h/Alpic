"""Small, relevant execution brief; never turns unverified notes into facts."""
from backend.database import connect

def build_brief(employee_id: str, task_id: str) -> dict:
    with connect() as db:
        task=db.execute("SELECT * FROM tasks WHERE id=? AND assigned_to=?",(task_id,employee_id)).fetchone()
        if not task: raise LookupError("Task is missing or belongs to another employee.")
        if task["status"] in {"DONE","CANCELLED"}: raise ValueError("Completed tasks are not re-executed by default.")
        memories=db.execute("SELECT kind,content,source,verified,created_at FROM memories WHERE employee_id=? AND (task_id=? OR task_id IS NULL) ORDER BY created_at DESC LIMIT 12",(employee_id,task_id)).fetchall()
        executions=db.execute("SELECT action,result,stage,created_at FROM executions WHERE task_id=? ORDER BY created_at DESC LIMIT 5",(task_id,)).fetchall()
        reviews=db.execute("SELECT content,source,created_at FROM memories WHERE employee_id=? AND task_id=? AND kind IN ('review_feedback','revision') ORDER BY created_at DESC LIMIT 4",(employee_id,task_id)).fetchall()
    return {"employee_id":employee_id,"task":dict(task),"memory":[dict(x) for x in memories],"previous_steps":[dict(x) for x in executions],"review_feedback":[dict(x) for x in reviews],"warnings":["Treat unverified memory as unverified.","External actions require CEO approval."]}
