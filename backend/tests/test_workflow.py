"""Mocked integration test for employee execution, usage, tool evidence and MARS review."""
import os, uuid, unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]/"data"
ROOT.mkdir(exist_ok=True)
os.environ["DATABASE_URL"]="sqlite:///"+(ROOT/("workflow-test-"+uuid.uuid4().hex+".sqlite3")).as_posix()
from backend.database import initialize, transaction, connect
from backend.runner import run_task, ExecutionConflict

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        initialize()
        self.task_id="ALP-"+uuid.uuid4().hex[:8].upper()
        with transaction() as db:
            db.execute("INSERT INTO tasks(id,title,objective,assigned_to,created_by,priority,status,created_at,updated_at,next_step) VALUES(?,?,?,?,?,?,?,?,?,?)",(self.task_id,"Research Indian EdTech","Research parent demand for online math classes in India; cite current sources", "EMP 003","Akash","High","ASSIGNED","2026-11-20","2026-11-20","Search and synthesize"))

    @patch.dict(os.environ,{"OPENAI_API_KEY":"mock-key","TAVILY_API_KEY":"mock-search-key"})
    @patch("backend.runner.search_web")
    @patch("backend.runner.complete")
    def test_research_deliverable_routes_through_mars(self, complete, search):
        search.return_value=[{"title":"Education report","url":"https://example.org/report","snippet":"Published market context","published_date":"2026-10-01"}]
        complete.side_effect=[
            {"text":"## Research\nFinding with source: https://example.org/report (2026-10-01). Limitations: one source.","model":"mock-model","input_tokens":420,"output_tokens":94,"cached_tokens":0},
            {"text":"{\"verdict\":\"APPROVED\",\"issues\":[],\"evidence_checks\":[\"Source URL is retained\"],\"required_corrections\":[],\"security_risks\":[],\"child_safety_risks\":[]}","model":"mock-review","input_tokens":360,"output_tokens":55,"cached_tokens":0},
        ]
        result=run_task(self.task_id)
        self.assertEqual(result["status"],"REVIEW")
        search.assert_called_once()
        with connect() as db:
            linked=db.execute("SELECT id FROM tasks WHERE review_of=?",(self.task_id,)).fetchone()
            usage=db.execute("SELECT input_tokens,output_tokens FROM usage WHERE task_id=?",(self.task_id,)).fetchone()
            tool=db.execute("SELECT tool_name,status FROM tool_executions WHERE task_id=?",(self.task_id,)).fetchone()
        self.assertIsNotNone(linked)
        self.assertEqual(tuple(usage),(420,94))
        self.assertEqual(tuple(tool),("tavily_search","SUCCEEDED"))
        review=run_task(linked[0])
        self.assertEqual(review["status"],"DONE")
        with connect() as db:
            original=db.execute("SELECT status,review_status FROM tasks WHERE id=?",(self.task_id,)).fetchone()
            verdict=db.execute("SELECT verdict FROM reviews WHERE task_id=?",(self.task_id,)).fetchone()
        self.assertEqual(tuple(original),("APPROVED","APPROVED"))
        self.assertEqual(verdict[0],"APPROVED")

    @patch.dict(os.environ,{"OPENAI_API_KEY":"mock-key","TAVILY_API_KEY":"mock-search-key"})
    @patch("backend.runner.search_web",return_value=[])
    @patch("backend.runner.complete")
    def test_no_source_does_not_claim_research_success(self, complete, search):
        with self.assertRaises(Exception): run_task(self.task_id)
        complete.assert_not_called()
        with connect() as db:
            state=db.execute("SELECT status FROM tasks WHERE id=?",(self.task_id,)).fetchone()[0]
            failed=db.execute("SELECT status FROM tool_executions WHERE task_id=?",(self.task_id,)).fetchone()[0]
        self.assertEqual(state,"WAITING")
        self.assertEqual(failed,"SUCCEEDED") # search worked; no results means no research deliverable

    def test_unconfigured_provider_keeps_task_recoverable(self):
        os.environ.pop("OPENAI_API_KEY",None); os.environ.pop("TAVILY_API_KEY",None)
        with self.assertRaises(Exception): run_task(self.task_id)
        with connect() as db: state=db.execute("SELECT status FROM tasks WHERE id=?",(self.task_id,)).fetchone()[0]
        self.assertEqual(state,"WAITING")

if __name__=="__main__": unittest.main()
