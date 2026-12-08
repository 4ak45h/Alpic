"""CEO-controlled ALPIC OS API. AI calls are opt-in and never silently mocked."""
from __future__ import annotations
import hmac, json, os, uuid
from datetime import datetime, timezone
from typing import Literal
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .database import connect, initialize, transaction
from .registry import EMPLOYEES
from .runner import BudgetExhausted, ExecutionConflict, run_task
from .runner import run_earth_financial_analysis
from .provider import IntegrationUnavailable, ai_configuration, ai_is_configured
from agents.earth.financial_analysis import FinancialInputs

load_dotenv()
app = FastAPI(title="ALPIC OS", version="0.1.0", description="CEO-controlled workforce operations API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000","http://127.0.0.1:3000"], allow_methods=["GET","POST","PATCH"], allow_headers=["Authorization","Content-Type"])
@app.on_event("startup")
def startup() -> None: initialize()

def now() -> str: return datetime.now(timezone.utc).isoformat()
def auth(authorization: str | None = Header(default=None)) -> str:
    expected = os.getenv("CEO_API_TOKEN", "")
    if not expected: raise HTTPException(503, "Set CEO_API_TOKEN in .env before using the CEO API.")
    supplied = authorization.removeprefix("Bearer ") if authorization else ""
    if not hmac.compare_digest(supplied, expected): raise HTTPException(401, "CEO authentication required.")
    return "Akash"
def audit(db, actor, action, entity, entity_id, detail):
    db.execute("INSERT INTO audit(actor,action,entity_type,entity_id,detail,created_at) VALUES(?,?,?,?,?,?)", (actor,action,entity,entity_id,detail,now()))

class TaskIn(BaseModel):
    title: str = Field(min_length=2,max_length=180)
    objective: str = Field(min_length=4,max_length=5000)
    assigned_to: str
    priority: Literal["Low","Normal","High","Urgent"] = "Normal"
    due_at: str | None = None
    budget_tokens: int | None = Field(default=None,ge=1,le=1000000)
class StatusIn(BaseModel): status: Literal["CANCELLED"]
class ApprovalIn(BaseModel):
    employee_id: str
    task_id: str | None = None
    reason: str = Field(min_length=2,max_length=3000)
    proposed_action: str = Field(min_length=2,max_length=1000)
    evidence: str = Field(min_length=2,max_length=5000)
    consequences: str = Field(min_length=2,max_length=3000)
class ApprovalDecision(BaseModel): decision: Literal["APPROVE","REJECT","REQUEST_CHANGES"]; note: str = Field(min_length=2,max_length=3000)
class MessageIn(BaseModel): recipient: str; task_id: str | None = None; type: str; subject: str; content: str; priority: Literal["Low","Normal","High","Critical"] = "Normal"; required_action: str | None = None
class MemoryIn(BaseModel): employee_id: str; task_id: str | None = None; kind: str; content: str; source: str | None = None; verified: bool = False
class CommandIn(BaseModel): objective: str = Field(min_length=10,max_length=5000)

def dicts(rows): return [dict(r) for r in rows]
@app.get("/api/health")
def health():
    try: ai=ai_configuration(); provider=ai["provider"]; model=ai["model"]
    except IntegrationUnavailable: provider=os.getenv("AI_PROVIDER","openai").strip().lower() or "openai"; model=None
    return {"status":"ok","database":"sqlite-local","ai_configured":ai_is_configured(),"ai_provider":provider,"ai_model":model,"search_configured":bool(os.getenv("TAVILY_API_KEY"))}
@app.get("/api/bootstrap")
def bootstrap(_=Depends(auth)):
    with connect() as db:
        statuses={r["id"]:r["status"] for r in db.execute("SELECT id,status FROM employees").fetchall()}
        tasks=dicts(db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT 100").fetchall())
        approvals=dicts(db.execute("SELECT * FROM approvals ORDER BY created_at DESC LIMIT 100").fetchall())
        messages=dicts(db.execute("SELECT * FROM messages ORDER BY created_at DESC LIMIT 100").fetchall())
        recent=dicts(db.execute("SELECT * FROM audit ORDER BY created_at DESC LIMIT 30").fetchall())
        spend_row=db.execute("SELECT SUM(cost_usd),COUNT(cost_usd),COUNT(*) FROM usage").fetchone()
    employees=[{**e,"status":statuses.get(e["id"],e["status"])} for e in EMPLOYEES]
    ai_status=health()
    return {"employees":employees,"tasks":tasks,"approvals":approvals,"messages":messages,"activity":recent,"spend_usd":spend_row[0] if spend_row[1] else None,"usage_records":spend_row[2],"integrations":{"ai":ai_status["ai_configured"],"ai_provider":ai_status["ai_provider"],"ai_model":ai_status["ai_model"],"search":bool(os.getenv("TAVILY_API_KEY")),"database":"SQLite local starter"}}
@app.get("/api/resources")
def resources(_=Depends(auth)):
    """Return actual recorded provider use, task token budgets and tool outcomes."""
    with connect() as db:
        totals=dict(db.execute("SELECT COUNT(*) calls,COALESCE(SUM(input_tokens),0) input_tokens,COALESCE(SUM(output_tokens),0) output_tokens,COALESCE(SUM(cached_tokens),0) cached_tokens,SUM(cost_usd) recorded_cost_usd,COUNT(cost_usd) priced_calls,AVG(duration_ms) average_duration_ms FROM usage").fetchone())
        by_employee=dicts(db.execute("SELECT e.id employee_id,e.name,COUNT(u.id) calls,COALESCE(SUM(u.input_tokens),0) input_tokens,COALESCE(SUM(u.output_tokens),0) output_tokens,SUM(u.cost_usd) recorded_cost_usd FROM employees e LEFT JOIN usage u ON u.employee_id=e.id WHERE e.id!='EMP 002' GROUP BY e.id,e.name ORDER BY e.id").fetchall())
        recent=dicts(db.execute("SELECT u.id,u.employee_id,e.name employee_name,u.task_id,t.title task_title,u.model,u.input_tokens,u.output_tokens,u.cached_tokens,u.cost_usd,u.duration_ms,u.recorded_at FROM usage u LEFT JOIN employees e ON e.id=u.employee_id LEFT JOIN tasks t ON t.id=u.task_id ORDER BY u.recorded_at DESC,u.id DESC LIMIT 50").fetchall())
        budgets=dicts(db.execute("SELECT t.id task_id,t.title,t.assigned_to,t.status,COALESCE(t.budget_tokens,?) budget_tokens,COALESCE(SUM(COALESCE(u.input_tokens,0)+COALESCE(u.output_tokens,0)),0) used_tokens FROM tasks t LEFT JOIN usage u ON u.task_id=t.id WHERE t.status NOT IN ('DONE','CANCELLED') GROUP BY t.id ORDER BY t.updated_at DESC LIMIT 50",(int(os.getenv("MAX_TOKENS_PER_TASK","20000")),)).fetchall())
        tools=dicts(db.execute("SELECT status,COUNT(*) count FROM tool_executions GROUP BY status").fetchall())
    return {"totals":totals,"by_employee":by_employee,"recent":recent,"task_budgets":budgets,"tool_outcomes":tools,"cost_note":"Costs are shown only when a usage record contains a provider-supplied or configured cost. No price is inferred."}
@app.post("/api/tasks",status_code=201)
def create_task(body: TaskIn, actor=Depends(auth)):
    valid={e["id"] for e in EMPLOYEES if e["id"]!="EMP 002"}
    if body.assigned_to not in valid: raise HTTPException(422,"Assign to an active employee.")
    task_id="ALP-"+uuid.uuid4().hex[:8].upper(); stamp=now()
    with transaction() as db:
        db.execute("INSERT INTO tasks(id,title,objective,assigned_to,created_by,priority,status,due_at,created_at,updated_at,budget_tokens,next_step) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(task_id,body.title,body.objective,body.assigned_to,actor,body.priority,"ASSIGNED",body.due_at,stamp,stamp,body.budget_tokens,"Load proxy-brain context and check configured tools."))
        db.execute("INSERT INTO memories(employee_id,task_id,kind,content,source,verified,created_at) VALUES(?,?,?,?,?,?,?)",(body.assigned_to,task_id,"task_assignment",body.objective,actor,1,stamp))
        audit(db,actor,"TASK_CREATED","task",task_id,body.title)
    return {"id":task_id,"status":"ASSIGNED"}
@app.post("/api/commands",status_code=202)
def command(body: CommandIn, actor=Depends(auth)):
    """Persist an objective for SUN; execution requires explicitly configured provider."""
    task=TaskIn(title="CEO objective intake",objective=body.objective,assigned_to="EMP 001",priority="High")
    result=create_task(task,actor)
    if not ai_is_configured():
        return {**result,"execution":"QUEUED","message":"SUN has the objective in the durable task queue. Configure AI_PROVIDER and its matching API key to enable agent execution."}
    return {**result,"execution":"QUEUED","message":"Objective queued for SUN; open Task Manager and press Run to start it. Queuing alone does not call the model."}
@app.patch("/api/tasks/{task_id}")
def update_task(task_id: str, body: StatusIn, actor=Depends(auth)):
    with transaction() as db:
        row=db.execute("SELECT id,status FROM tasks WHERE id=?",(task_id,)).fetchone()
        if not row: raise HTTPException(404,"Task not found.")
        if row["status"] not in {"ASSIGNED","WAITING","BLOCKED"}: raise HTTPException(409,"Only queued or blocked tasks can be cancelled manually; execution and review statuses are managed by the workflow.")
        db.execute("UPDATE tasks SET status=?,updated_at=? WHERE id=?",(body.status,now(),task_id)); audit(db,actor,"TASK_STATUS_CHANGED","task",task_id,body.status)
    return {"id":task_id,"status":body.status}
@app.post("/api/tasks/{task_id}/run")
def execute_task(task_id: str, actor=Depends(auth)):
    """Explicit CEO-triggered execution. A configured provider is required."""
    try:
        result=run_task(task_id)
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ExecutionConflict as exc: raise HTTPException(409,str(exc)) from exc
    except BudgetExhausted as exc: raise HTTPException(429,str(exc)) from exc
    except IntegrationUnavailable as exc: raise HTTPException(503,str(exc)) from exc
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    with transaction() as db: audit(db,actor,"TASK_EXECUTED","task",task_id,"Deliverable stored; independent review routed where applicable.")
    return result
@app.post("/api/tasks/{task_id}/earth-analysis")
def earth_analysis(task_id: str, body: FinancialInputs, actor=Depends(auth)):
    """EARTH's deterministic Python model; inputs and formulas are retained for review."""
    try:
        result=run_earth_financial_analysis(task_id,body)
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ExecutionConflict as exc: raise HTTPException(409,str(exc)) from exc
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    except RuntimeError as exc: raise HTTPException(500,str(exc)) from exc
    with transaction() as db: audit(db,actor,"EARTH_FINANCIAL_MODEL_CREATED","task",task_id,"Deterministic calculation saved; MARS review queued.")
    return result
@app.get("/api/messages")
def get_messages(employee: str | None=None, task_id: str | None=None, priority: str | None=None, message_type: str | None=None, _=Depends(auth)):
    clauses=[]; args=[]
    for key,val in [("sender",employee),("task_id",task_id),("priority",priority),("type",message_type)]:
        if val: clauses.append(f"{key}=?"); args.append(val)
    query="SELECT * FROM messages"+(" WHERE "+" AND ".join(clauses) if clauses else "")+" ORDER BY created_at DESC"
    with connect() as db: return dicts(db.execute(query,args).fetchall())
@app.post("/api/messages",status_code=201)
def send_message(body: MessageIn, actor=Depends(auth)):
    mid="MSG-"+uuid.uuid4().hex[:8].upper(); stamp=now()
    with transaction() as db:
        db.execute("INSERT INTO messages(id,sender,recipient,task_id,type,subject,content,priority,created_at,required_action) VALUES(?,?,?,?,?,?,?,?,?,?)",(mid,"CEO",body.recipient,body.task_id,body.type,body.subject,body.content,body.priority,stamp,body.required_action))
        db.execute("INSERT INTO memories(employee_id,task_id,kind,content,source,verified,created_at) VALUES(?,?,?,?,?,?,?)",(body.recipient,body.task_id,"message",body.content,mid,1,stamp)); audit(db,actor,"MESSAGE_SENT","message",mid,body.subject)
    return {"id":mid,"created_at":stamp}
@app.get("/api/approvals")
def list_approvals(status: Literal["PENDING","APPROVED","REJECTED","CHANGES_REQUESTED","ALL"]="PENDING", _=Depends(auth)):
    with connect() as db:
        if status=="ALL": return dicts(db.execute("SELECT * FROM approvals ORDER BY created_at DESC").fetchall())
        return dicts(db.execute("SELECT * FROM approvals WHERE status=? ORDER BY created_at DESC",(status,)).fetchall())
@app.post("/api/approvals",status_code=201)
def request_approval(body: ApprovalIn, actor=Depends(auth)):
    active={employee["id"] for employee in EMPLOYEES if employee["id"]!="EMP 002"}
    if body.employee_id not in active: raise HTTPException(422,"Approval requester must be an active employee.")
    if body.task_id:
        with connect() as db:
            if not db.execute("SELECT 1 FROM tasks WHERE id=?",(body.task_id,)).fetchone(): raise HTTPException(404,"Linked task not found.")
    aid="APR-"+uuid.uuid4().hex[:8].upper(); stamp=now()
    with transaction() as db:
        db.execute("INSERT INTO approvals(id,employee_id,task_id,reason,proposed_action,evidence,consequences,created_at) VALUES(?,?,?,?,?,?,?,?)",(aid,body.employee_id,body.task_id,body.reason,body.proposed_action,body.evidence,body.consequences,stamp)); audit(db,actor,"APPROVAL_REQUESTED","approval",aid,body.proposed_action)
    return {"id":aid,"status":"PENDING"}
@app.post("/api/approvals/{approval_id}/decision")
def decide_approval(approval_id: str, body: ApprovalDecision, actor=Depends(auth)):
    status={"APPROVE":"APPROVED","REJECT":"REJECTED","REQUEST_CHANGES":"CHANGES_REQUESTED"}[body.decision]
    with transaction() as db:
        row=db.execute("SELECT status FROM approvals WHERE id=?",(approval_id,)).fetchone()
        if not row: raise HTTPException(404,"Approval not found.")
        if row["status"]!="PENDING": raise HTTPException(409,"This approval already has a decision.")
        db.execute("UPDATE approvals SET status=?,decision=?,decided_at=? WHERE id=?",(status,body.note,now(),approval_id)); audit(db,actor,"APPROVAL_DECIDED","approval",approval_id,status+": "+body.note)
    return {"id":approval_id,"status":status}
@app.get("/api/memory")
def memories(employee: str|None=None, query: str|None=None, _=Depends(auth)):
    where=[]; args=[]
    if employee: where.append("employee_id=?"); args.append(employee)
    if query: where.append("content LIKE ?"); args.append("%"+query+"%")
    sql="SELECT * FROM memories"+(" WHERE "+" AND ".join(where) if where else "")+" ORDER BY created_at DESC LIMIT 200"
    with connect() as db: return dicts(db.execute(sql,args).fetchall())
@app.post("/api/memory",status_code=201)
def add_memory(body: MemoryIn, actor=Depends(auth)):
    stamp=now()
    with transaction() as db:
        cur=db.execute("INSERT INTO memories(employee_id,task_id,kind,content,source,verified,created_at) VALUES(?,?,?,?,?,?,?)",(body.employee_id,body.task_id,body.kind,body.content,body.source,int(body.verified),stamp)); audit(db,actor,"MEMORY_ADDED","memory",str(cur.lastrowid),body.kind)
    return {"id":cur.lastrowid,"created_at":stamp}
@app.get("/api/audit")
def get_audit(limit: int=Query(default=100,ge=1,le=500), _=Depends(auth)):
    with connect() as db: return dicts(db.execute("SELECT * FROM audit ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall())
