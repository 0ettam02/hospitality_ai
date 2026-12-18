import json
from datetime import date
from typing import Literal, Annotated
from fastapi import APIRouter, Request, Response, Query
from app.api import contracts as c
from app.auth import security as auth
from app.auth.security import Read, Write, Admin, Database, Current
from app.agents.graph import submit
from app.agents.provider import provider
from app.core.config import cfg
from app.core.common import require, encode, safe
from app.integrations.mock import MockPMSConnector
from app.learning import teach, optimizer, intent
from app.learning.gepa_local import available as gepa_available
from app.memory.store import SQLiteMemory, has_fts
from app.models.training import TrainingExample
from app.policies.tools import invoke, RESTRICTED
from app.schemas.actions import Action, TaskInput, Procedure
from app.services.analytics import analytics
from app.skills import registry
from app.workers.health import worker_active

router = APIRouter(prefix="/api/v1")
Limit = Annotated[int, Query(ge=1, le=500)]
Offset = Annotated[int, Query(ge=0)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(store: Database, response: Response, strict: bool = False) -> c.Readiness:
    database = bool(
        store.first("SELECT id FROM hotels LIMIT 1")
        and store.first("PRAGMA foreign_keys")["foreign_keys"]
        and store.first("PRAGMA journal_mode")["journal_mode"] == "wal"
    )
    worker = worker_active()
    available = provider().health()
    operational = database and worker and available
    if strict and not operational:
        response.status_code = 503
    return c.Readiness(database=database, fts5=has_fts(store), worker=worker,
                       provider=cfg.ai_provider, model=cfg.model,
                       available=available, ready=operational)


@router.post("/auth/login")
def login(body: auth.Credentials, response: Response, request: Request, store: Database) -> auth.Identity:
    return auth.login(body, response, request, store)


@router.get("/auth/me")
def me(user: Current) -> auth.Identity:
    return user


@router.post("/auth/logout")
def logout(request: Request, response: Response, store: Database, user: Current) -> dict:
    store.execute("DELETE FROM sessions WHERE id=?", (auth.digest(request.cookies[auth.COOKIE]),))
    response.delete_cookie(auth.COOKIE)
    return {"ok": True}


@router.get("/hotels")
def hotels(user: Current, store: Database) -> list[c.Hotel]:
    return store.rows("SELECT h.id,h.name,m.role FROM hotels h JOIN hotel_memberships m "
                      "ON h.id=m.hotel_id WHERE m.user_id=? ORDER BY h.id", user.id)


@router.get("/users")
def users(repo: Admin) -> list[c.Row]:
    return repo.db.rows("SELECT m.*,u.email FROM hotel_memberships m JOIN users u ON u.id=m.user_id "
                        "WHERE hotel_id=?", repo.hotel)


@router.post("/users", status_code=201)
def add_user(body: auth.Member, repo: Admin) -> c.Row:
    return auth.create_member(repo, body)


@router.patch("/users/{key}")
def role(key: str, body: c.UserRole, repo: Admin) -> c.Row:
    member = repo.get("hotel_memberships", key)
    require(member["role"] != "platform_admin" and member["user_id"] != repo.actor)
    repo.audit("user.role", key)
    return repo.edit("hotel_memberships", key, role=body.role)


@router.get("/settings")
def settings(repo: Read) -> dict:
    return repo.one("policies") | {"model": cfg.model, "provider": cfg.ai_provider,
        "gepa_available": gepa_available(),
        "auto_promotion": cfg.learning_auto_promotion, "learning_enabled": cfg.learning_enabled,
        "max_calls": cfg.ai_max_tool_calls, "retention": cfg.retention_days}


@router.patch("/settings")
def policy(body: c.Policy, repo: Admin) -> c.Row:
    if body.name:
        repo.db.execute("UPDATE hotels SET name=? WHERE id=?", (body.name, repo.hotel))
    changes = body.model_dump(exclude_none=True, exclude={"name"})
    current = repo.one("policies")
    repo.audit("policy.updated", encode(changes))
    return repo.edit("policies", current["id"], **changes) if changes else current


@router.get("/analytics")
def metrics(repo: Read, days: Annotated[int, Query(ge=1, le=90)]=7) -> c.Analytics:
    return analytics(repo, days)


@router.get("/agents")
def agents(repo: Read) -> list[c.Row]:
    rows = repo.all("agents", order="created_at")
    for row in rows:
        row["model"] = cfg.model
        row["tools"] = [r["tool"] for r in repo.all("agent_tool_permissions", agent_id=row["id"])]
        row["skills"] = [r["name"] for r in repo.all("skills", agent_id=row["id"])]
        where = "hotel_id=? AND agent_id=?"
        row["metrics"] = repo.db.first(f"SELECT count(*) AS tasks,sum(state='completed') AS completed FROM tasks WHERE {where}",
                                     repo.hotel, row["id"])
    return rows


@router.patch("/agents/{key}")
def configure(key: str, body: c.Change, repo: Admin) -> c.Row:
    agent = repo.get("agents", key)
    require(agent["implemented"] and body.model_dump(exclude_none=True))
    repo.audit("agent.updated", key)
    return repo.edit("agents", key, **body.model_dump(exclude_none=True))


@router.get("/tasks")
def tasks(repo: Read, state: str | None=None, limit: Limit=100, offset: Offset=0) -> list[c.Task]:
    return repo.all("tasks", limit=limit, offset=offset, **({"state": state} if state else {}))


@router.post("/tasks", status_code=202)
def create(body: TaskInput, repo: Write) -> c.Task:
    row = submit(repo, body)
    return row | {"job_id": repo.one("scheduled_jobs", kind="task", subject=row["id"])["id"]}


@router.get("/tasks/{key}")
def task(key: str, repo: Read) -> dict:
    return repo.get("tasks", key) | {"steps": repo.all("execution_steps", task_id=key, order="created_at"),
        "calls": repo.all("tool_calls", task_id=key, order="created_at"), "execution": repo.one("task_executions", task_id=key)}


@router.post("/tasks/{key}/execute", status_code=202)
def execute(key: str, repo: Write) -> c.Job:
    row = repo.get("tasks", key)
    require(row["state"] in ("queued", "running"), "Task non eseguibile", 409)
    return repo.enqueue("task", key, row["priority"])


@router.post("/tasks/{key}/cancel")
def cancel(key: str, repo: Write) -> c.Task:
    row = repo.get("tasks", key)
    execution = repo.one("task_executions", task_id=key)
    require(row["state"] in ("queued", "running", "pending_approval") and execution["stage"] <= 6,
            "Task già eseguito", 409)
    for job in repo.all("scheduled_jobs", kind="task", subject=key):
        if job["state"] in ("queued", "running"):
            repo.edit("scheduled_jobs", job["id"], state="cancelled")
    for item in repo.all("approvals", task_id=key, state="pending"):
        repo.edit("approvals", item["id"], state="cancelled")
    repo.audit("task.cancelled", key)
    return repo.edit("tasks", key, state="cancelled")


@router.get("/jobs/{key}")
def job_status(key: str, repo: Read) -> c.Job:
    return repo.get("scheduled_jobs", key)


@router.get("/skills/{key}/versions")
def versions(key: str, repo: Read) -> list[c.Version]:
    repo.get("skills", key)
    return repo.all("skill_versions", skill_id=key, order="version DESC")


@router.post("/skills/{key}/versions", status_code=201)
def revision(key: str, body: Procedure, repo: Write) -> c.Version:
    return registry.draft(repo, repo.get("skills", key), body)


@router.patch("/skills/{key}")
def autonomy(key: str, body: c.Change, repo: Admin) -> c.Row:
    require(body.autonomy is not None)
    repo.audit("skill.autonomy", key)
    return repo.edit("skills", key, autonomy=body.autonomy)


def selected(repo, key, body):
    version = repo.get("skill_versions", body.version_id)
    require(version["skill_id"] == key)
    return version


@router.post("/skills/{key}/evaluate", status_code=202)
def test_version(key: str, body: c.Selection, repo: Write) -> c.Job:
    version = selected(repo, key, body)
    require(version["state"] in ("draft", "candidate"), "Versione già valutata", 409)
    return repo.enqueue("evaluate", version["id"])


@router.post("/skills/{key}/activate")
def activate(key: str, body: c.Selection, repo: Admin) -> c.Row:
    version = selected(repo, key, body)
    item = repo.one("approvals", version_id=version["id"], state="pending")
    require(item, "Validazione richiesta", 409)
    return registry.decide(repo, item["id"], True)


@router.post("/skills/{key}/rollback")
def rollback(key: str, body: c.Selection, repo: Admin) -> c.Version:
    return registry.deploy(repo, selected(repo, key, body), True)


@router.post("/approvals/{key}")
def approve(key: str, body: c.Decision, repo: Admin) -> c.Row:
    return registry.decide(repo, key, body.accept)


@router.post("/demonstrations", status_code=201)
def demo(body: teach.Lesson, repo: Write) -> c.Row:
    return teach.start(repo, body)


@router.get("/demonstrations/open")
def open_lessons(repo: Write) -> list[c.Row]:
    return repo.all("demonstrations", user_id=repo.actor, state="recording")


@router.get("/demonstrations/{key}/steps")
def recorded_steps(key: str, repo: Write) -> list[teach.RecordedStep]:
    return teach.details(repo, key)


@router.patch("/demonstrations/{key}/steps/{step_id}")
def annotate_step(key: str, step_id: str, body: teach.Annotation, repo: Write) -> c.Row:
    return teach.annotate(repo, key, step_id, body)


@router.post("/demonstrations/{key}/cancel")
def cancel_lesson(key: str, repo: Write) -> c.Row:
    return teach.cancel(repo, key)


@router.post("/demonstrations/{key}/steps")
def step(key: str, body: teach.DemonstrationAction, repo: Write) -> dict:
    return teach.record(repo, key, body)


@router.post("/demonstrations/{key}/finish", status_code=202)
def finish(key: str, body: teach.Finish, repo: Write) -> c.Job:
    return teach.finish(repo, key, body)


@router.post("/feedback", status_code=201)
def correction(body: c.Feedback, repo: Write) -> c.Row:
    task = repo.get("tasks", body.task_id)
    version = repo.get("skill_versions", task["version_id"])
    skill = repo.get("skills", version["skill_id"])
    require(skill["intent"] == "late_checkout" and body.rule.free_until >= 12 and task["state"] == "completed")
    repo.audit("feedback.received", task["id"])
    return repo.add("feedback", skill_id=skill["id"], task_id=task["id"], correction=encode(body.rule.model_dump()))


@router.get("/learning/missing")
def missing_intents(repo: Read) -> list[c.MissingIntent]:
    return intent.missing(repo)


@router.post("/feedback/intent", status_code=201)
def label_intent(body: c.IntentFeedback, repo: Write) -> c.Row:
    return intent.label_failure(repo, body)


@router.get("/learning")
def learning(repo: Read) -> dict:
    return optimizer.analyze(repo)


@router.post("/learning/cycles", status_code=202)
def learn(repo: Write) -> c.Job:
    return teach.cycle(repo)


@router.post("/learning/optimize", status_code=202)
def optimize(repo: Admin, method: Literal["deterministic", "gepa"]="deterministic") -> c.Job:
    if method == "deterministic":
        return teach.cycle(repo)
    require(cfg.ai_provider != "demo" and cfg.learning_enabled, "GEPA richiede un provider locale", 409)
    require(gepa_available(), "Installa il gruppo optimizer per usare DSPy e GEPA", 409)
    require(repo.one("policies")["learning"] == "running" and repo.one("feedback", applied=0),
            "Servono un ciclo abilitato e feedback in attesa", 409)
    optimizer.prepare_gepa(repo)
    return repo.enqueue("gepa", repo.add("learning_cycles", state="queued")["id"])


@router.patch("/learning")
def control(body: c.Control, repo: Admin) -> c.Row:
    if body.state == "stopped":
        for row in repo.all("learning_cycles", state="queued"):
            repo.edit("learning_cycles", row["id"], state="cancelled")
            for job in repo.all("scheduled_jobs", subject=row["id"]):
                repo.edit("scheduled_jobs", job["id"], state="cancelled")
    repo.audit("learning."+body.state, repo.hotel)
    return repo.edit("policies", repo.one("policies")["id"], learning=body.state)


@router.get("/learning/export")
def export(repo: Admin) -> list[TrainingExample]:
    data = []
    for version in repo.all("skill_versions", state="active"):
        # Only the synthetic fee dataset can leave the operational store.
        run = repo.one("optimization_runs", version_id=version["id"])
        if run and run["method"] != "intent" and repo.one("skill_evaluations", version_id=version["id"], passed=1):
            data.extend({"version": version["id"], "sample": json.loads(item["sample"])}
                        for item in repo.all("skill_test_cases", version_id=version["id"], split="train"))
    return data


@router.get("/memories")
def memories(repo: Read, q: str="", kind: Literal["semantic", "episodic", "procedural"] | None=None,
             semantic: bool=False) -> list[c.Row]:
    return SQLiteMemory(repo).search(safe(q), kind, semantic)


@router.post("/memories")
def note(body: c.Note, repo: Write) -> c.Row:
    repo.audit("memory.created", repo.actor)
    return SQLiteMemory(repo).save("semantic", body.body, repo.actor)


@router.patch("/memories/{key}")
def edit_note(key: str, body: c.Note, repo: Admin) -> c.Row:
    require(repo.get("memories", key)["kind"] == "semantic")
    repo.audit("memory.updated", key)
    return SQLiteMemory(repo).save("semantic", body.body, repo.actor, key)


@router.delete("/memories/{key}")
def delete(key: str, repo: Admin) -> dict:
    SQLiteMemory(repo).remove(key)
    repo.audit("memory.deleted", key)
    return {"ok": True}


@router.post("/pms/actions")
def action(body: Action, repo: Write) -> c.Row:
    if body.tool in RESTRICTED:
        require(repo.one("hotel_memberships", user_id=repo.actor)["role"] in auth.ADMIN)
    return invoke(repo, body.tool, body.params, "manual:"+body.token)


@router.post("/pms/guests", status_code=201)
def guest(body: c.Guest, repo: Write) -> c.Row:
    row = repo.add("guests", name=body.name, loyal=int(body.loyal))
    repo.audit("guest.created", row["id"])
    return row


@router.get("/pms/availability")
def available(arrival: date, departure: date, repo: Read) -> list[c.Row]:
    return [room for room in repo.all("rooms") if MockPMSConnector(repo).free(room, str(arrival), str(departure))]


@router.post("/pms/{resource}/{key}/close")
def close(resource: Literal["requests", "housekeeping", "maintenance"], key: str, repo: Write) -> c.Row:
    table = {"requests": "guest_requests", "housekeeping": "housekeeping_tasks", "maintenance": "maintenance_tickets"}[resource]
    repo.audit(resource+".closed", key)
    return repo.edit(table, key, state="closed")


def collection(path, table):
    def listing(repo: Read, limit: Limit=100, offset: Offset=0) -> list[c.Row]:
        return repo.all(table, limit=limit, offset=offset)
    router.add_api_route("/"+path, listing, methods=["GET"], name="list_"+table, tags=["Collections"])


for path, table in {
    "skills": "skills", "versions": "skill_versions", "evaluations": "skill_evaluations",
    "experiences": "experiences", "feedback": "feedback", "demonstrations": "demonstrations",
    "learning/cycles": "learning_cycles", "learning/runs": "optimization_runs", "approvals": "approvals",
    "integrations": "integrations", "audit-logs": "audit_logs", "jobs": "scheduled_jobs",
    "pms/rooms": "rooms", "pms/room-types": "room_types", "pms/reservations": "reservations", "pms/guests": "guests",
    "pms/requests": "guest_requests", "pms/housekeeping": "housekeeping_tasks", "pms/maintenance": "maintenance_tickets",
    "pms/messages": "messages"
}.items():
    collection(path, table)
