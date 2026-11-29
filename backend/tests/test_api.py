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
from backend.database import transaction

class CompanyApiTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app); self.client.__enter__(); self.auth={"Authorization":"Bearer test-ceo-token"}
    def tearDown(self): self.client.__exit__(None,None,None)
    def test_auth_and_reserved_seat(self):
        self.assertEqual(self.client.get("/api/bootstrap").status_code,401)
        self.assertEqual(self.client.post("/api/tasks",headers=self.auth,json={"title":"Reserved","objective":"Must not assign","assigned_to":"EMP 002"}).status_code,422)

    def test_manual_task_updates_cannot_bypass_execution_or_review(self):
        created=self.client.post("/api/tasks",headers=self.auth,json={"title":"Controlled task","objective":"A task whose status can only be completed by the workflow","assigned_to":"EMP 004"})
        task_id=created.json()["id"]
        for status in ("IN_PROGRESS","REVIEW","APPROVED","DONE"):
            result=self.client.patch(f"/api/tasks/{task_id}",headers=self.auth,json={"status":status})
            self.assertEqual(result.status_code,422,status)
        cancelled=self.client.patch(f"/api/tasks/{task_id}",headers=self.auth,json={"status":"CANCELLED"})
        self.assertEqual(cancelled.status_code,200)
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
        history=self.client.get("/api/approvals?status=ALL",headers=self.auth)
        self.assertEqual(history.status_code,200)
        self.assertTrue(any(row["id"]==approval_id and row["status"]=="CHANGES_REQUESTED" for row in history.json()))

    def test_approval_request_validates_active_employee_and_linked_task(self):
        body={"employee_id":"EMP 002","reason":"Need decision","proposed_action":"Publish campaign","evidence":"Draft review","consequences":"Public release"}
        self.assertEqual(self.client.post("/api/approvals",headers=self.auth,json=body).status_code,422)
        body["employee_id"]="EMP 004"
        body["task_id"]="MISSING-TASK"
        self.assertEqual(self.client.post("/api/approvals",headers=self.auth,json=body).status_code,404)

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

    def test_earth_financial_model_is_deterministic_and_routes_to_mars(self):
        created=self.client.post("/api/tasks",headers=self.auth,json={"title":"Course feasibility","objective":"Calculate course profitability from supplied price, cost and learner assumptions","assigned_to":"EMP 005"})
        task_id=created.json()["id"]
        result=self.client.post(f"/api/tasks/{task_id}/earth-analysis",headers=self.auth,json={
            "course_price_inr":1000,"learners":20,"marketing_spend_inr":5000,
            "instructor_hours":10,"instructor_hourly_rate_inr":500,
            "platform_costs_inr":1000,"variable_cost_per_learner_inr":100,
            "pessimistic_learners":5,"optimistic_learners":40,
        })
        self.assertEqual(result.status_code,200,result.text)
        body=result.json()
        self.assertEqual(body["calculations"]["revenue_inr"],20000)
        self.assertEqual(body["calculations"]["profit_inr"],7000)
        self.assertEqual(body["recommendation"],"BUILD")
        self.assertTrue(body["review_task_id"])

    def test_earth_model_rejects_non_earth_tasks_and_incomplete_scenarios(self):
        created=self.client.post("/api/tasks",headers=self.auth,json={"title":"Other task","objective":"A sufficiently detailed objective for another employee","assigned_to":"EMP 003"})
        task_id=created.json()["id"]
        payload={"course_price_inr":1000,"learners":20}
        self.assertEqual(self.client.post(f"/api/tasks/{task_id}/earth-analysis",headers=self.auth,json=payload).status_code,422)
        earth=self.client.post("/api/tasks",headers=self.auth,json={"title":"Earth task","objective":"A sufficiently detailed objective for financial modeling","assigned_to":"EMP 005"}).json()
        payload["pessimistic_learners"]=5
        self.assertEqual(self.client.post(f"/api/tasks/{earth['id']}/earth-analysis",headers=self.auth,json=payload).status_code,422)

    def test_resource_monitor_returns_recorded_usage_and_task_budgets(self):
        with transaction() as db:
            db.execute("INSERT INTO usage(employee_id,model,input_tokens,output_tokens,cached_tokens,cost_usd,duration_ms,recorded_at) VALUES(?,?,?,?,?,?,?,?)",("EMP 001","test-model",120,30,12,None,45,"2026-11-29T00:00:00+00:00"))
        result=self.client.get("/api/resources",headers=self.auth)
        self.assertEqual(result.status_code,200)
        body=result.json()
        self.assertGreaterEqual(body["totals"]["calls"],1)
        sun=next(row for row in body["by_employee"] if row["employee_id"]=="EMP 001")
        self.assertGreaterEqual(sun["input_tokens"],120)
        self.assertIsNone(body["totals"]["recorded_cost_usd"])
        self.assertIn("no price is inferred",body["cost_note"].lower())

if __name__=="__main__": unittest.main()
