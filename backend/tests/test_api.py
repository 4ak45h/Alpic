"""HTTP-level authorization and CEO-control checks against an isolated local database."""
import os
import uuid
from unittest.mock import patch
from pathlib import Path
import unittest
from fastapi.testclient import TestClient

ROOT=Path(__file__).resolve().parents[2]/"data"
ROOT.mkdir(exist_ok=True)
os.environ["DATABASE_URL"]="sqlite:///"+(ROOT/("api-test-"+uuid.uuid4().hex+".sqlite3")).as_posix()
os.environ["CEO_API_TOKEN"]="test-ceo-token"
from backend.api import app

class CompanyApiTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app); self.client.__enter__(); self.auth={"Authorization":"Bearer test-ceo-token"}
    def tearDown(self): self.client.__exit__(None,None,None)
    def test_auth_and_reserved_seat(self):
        self.assertEqual(self.client.get("/api/bootstrap").status_code,401)
        self.assertEqual(self.client.post("/api/tasks",headers=self.auth,json={"title":"Reserved","objective":"Must not assign","assigned_to":"EMP 002"}).status_code,422)
    def test_task_queue_and_approval_decision(self):
        response=self.client.post("/api/commands",headers=self.auth,json={"objective":"Review Indian online math learning demand with evidence"})
        self.assertEqual(response.status_code,202)
        self.assertEqual(response.json()["execution"],"QUEUED")
        task_id=response.json()["id"]
        approval=self.client.post("/api/approvals",headers=self.auth,json={"employee_id":"EMP 004","reason":"Draft ready","proposed_action":"Publish course landing page","evidence":"Draft attached","consequences":"Public release","task_id":task_id})
        self.assertEqual(approval.status_code,201)
        approval_id=approval.json()["id"]
        decided=self.client.post(f"/api/approvals/{approval_id}/decision",headers=self.auth,json={"decision":"REQUEST_CHANGES","note":"Remove unverified outcomes"})
        self.assertEqual(decided.json()["status"],"CHANGES_REQUESTED")
        self.assertEqual(self.client.post(f"/api/approvals/{approval_id}/decision",headers=self.auth,json={"decision":"APPROVE","note":"ok"}).status_code,409)

    @patch.dict(os.environ,{"OPENAI_API_KEY":"","TAVILY_API_KEY":""})
    def test_run_without_credentials_saves_waiting_checkpoint(self):
        created=self.client.post("/api/tasks",headers=self.auth,json={"title":"Research demand","objective":"Research current parent demand with evidence","assigned_to":"EMP 003"})
        task_id=created.json()["id"]
        result=self.client.post(f"/api/tasks/{task_id}/run",headers=self.auth)
        self.assertEqual(result.status_code,503)
        task=next(t for t in self.client.get("/api/bootstrap",headers=self.auth).json()["tasks"] if t["id"]==task_id)
        self.assertEqual(task["status"],"WAITING")

    @patch.dict(os.environ,{"OPENAI_API_KEY":"","TAVILY_API_KEY":""})
    def test_run_requires_configured_integration_and_is_audited(self):
        created=self.client.post("/api/tasks",headers=self.auth,json={"title":"Market research","objective":"Find evidence about Indian online education demand","assigned_to":"EMP 003"})
        result=self.client.post(f"/api/tasks/{created.json()['id']}/run",headers=self.auth)
        self.assertEqual(result.status_code,503)
        self.assertIn("TAVILY_API_KEY",result.json()["detail"])

if __name__=="__main__": unittest.main()
