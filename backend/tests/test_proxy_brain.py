"""Persistence and continuity tests use a temporary, isolated SQLite database."""
import os
import uuid
import unittest
from pathlib import Path

class ProxyBrainTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[2]/"data"
        root.mkdir(exist_ok=True)
        self.db_path=root/("test-"+uuid.uuid4().hex+".sqlite3")
        os.environ["DATABASE_URL"]="sqlite:///"+self.db_path.as_posix()
        from backend.database import initialize
        initialize()

    def tearDown(self):
        self.db_path.unlink(missing_ok=True)

    def make_task(self):
        from backend.database import transaction
        with transaction() as db:
            db.execute("INSERT INTO tasks(id,title,objective,assigned_to,created_by,priority,status,created_at,updated_at,next_step) VALUES(?,?,?,?,?,?,?,?,?,?)",("ALP-TEST","Study demand","Research parent demand","EMP 003","Akash","Normal","ASSIGNED","2026-11-20","2026-11-20","Gather current sources"))

    def test_memory_persists_and_context_is_scoped(self):
        from proxy_brain.memory_writer import record
        from proxy_brain.context_builder import build_brief
        self.make_task()
        record("EMP 003","finding","Verified report note",task_id="ALP-TEST",source="https://example.org/report",verified=True)
        brief=build_brief("EMP 003","ALP-TEST")
        self.assertEqual(brief["task"]["id"],"ALP-TEST")
        self.assertEqual(brief["memory"][0]["source"],"https://example.org/report")
        self.assertEqual(brief["memory"][0]["verified"],1)

    def test_completed_task_cannot_be_reexecuted(self):
        from backend.database import transaction
        from proxy_brain.context_builder import build_brief
        self.make_task()
        with transaction() as db: db.execute("UPDATE tasks SET status='DONE' WHERE id='ALP-TEST'")
        with self.assertRaises(ValueError): build_brief("EMP 003","ALP-TEST")

    def test_checkpoint_is_recoverable(self):
        from backend.database import connect
        from proxy_brain.checkpoint_manager import checkpoint
        self.make_task()
        checkpoint("ALP-TEST","EMP 003","Fetch search results","Search credentials missing","WAITING")
        with connect() as db:
            task=db.execute("SELECT next_step FROM tasks WHERE id='ALP-TEST'").fetchone()
            event=db.execute("SELECT stage,result FROM executions WHERE task_id='ALP-TEST'").fetchone()
        self.assertEqual(task[0],"Fetch search results")
        self.assertEqual(event[0],"WAITING")
        self.assertIn("credentials missing",event[1])

    def test_employee_registry_and_instruction_version_are_persisted(self):
        from backend.database import connect
        with connect() as db:
            reserved=db.execute("SELECT active FROM employees WHERE id='EMP 002'").fetchone()
            sun=db.execute("SELECT version FROM employee_instructions WHERE employee_id='EMP 001'").fetchone()
            count=db.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        self.assertEqual(count,8)
        self.assertEqual(reserved[0],0)
        self.assertEqual(sun[0],1)

if __name__=="__main__": unittest.main()
