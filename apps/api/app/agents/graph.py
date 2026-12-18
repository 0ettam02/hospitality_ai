import json
from typing import TypedDict
from app.agents.provider import provider
from app.agents.routing import MISSING, catalog, options, learned_intent
from app.core.common import require, now, encode, Problem
from app.core.config import cfg
from app.memory.store import SQLiteMemory
from app.policies.tools import enabled, check_spec, execute
from app.repositories import db
from app.schemas.actions import Procedure, TaskInput, Params

NODES = ["receive", "identify", "retrieve", "select", "plan", "authorize", "tools",
         "validate", "approval", "experience", "evaluate"]


def submit(repo, body: TaskInput):
    old = repo.one("tasks", token=body.token)
    context = encode(Params.model_validate(body.model_dump(exclude={"agent_id", "request", "token", "priority"}))
                     .model_dump(mode="json"))
    if old:
        require(old["request"] == body.request and old["context"] == context, "Chiave già usata", 409)
        return old
    enabled(repo, "master")
    if body.agent_id:
        repo.get("agents", body.agent_id)
    row = repo.add("tasks", request=body.request, reference=body.reference, priority=body.priority,
                   user_id=repo.actor, state="queued", token=body.token, agent_id=body.agent_id, context=context)
    repo.add("task_executions", task_id=row["id"], checkpoint="{}")
    repo.enqueue("task", row["id"], body.priority)
    repo.audit("task.created", row["id"])
    return row


def authorize(repo, task):
    enabled(repo, "master")
    agent = enabled(repo, repo.get("agents", task["agent_id"])["code"])
    version = repo.get("skill_versions", task["version_id"])
    require(version["state"] == "active", "Versione cambiata, crea una nuova richiesta", 409)
    skill = repo.get("skills", version["skill_id"])
    require(skill["agent_id"] == agent["id"])
    spec = Procedure.model_validate_json(version["spec"])
    check_spec(repo, skill, spec)
    require(len(spec.steps) <= cfg.ai_max_tool_calls, "Budget strumenti superato")
    level = min(agent["autonomy"], skill["autonomy"], repo.one("agents", code="master")["autonomy"])
    approved = repo.one("approvals", task_id=task["id"], state="approved")
    if level <= 1:
        return spec, "observed" if not level else "advisory"
    if (level == 2 or spec.risk == "high" or repo.one("policies")["assisted"]) and not approved:
        return spec, "pending_approval"
    return spec, "running"


def experience(repo, task, outcome, cp):
    if repo.one("experiences", task_id=task["id"]):
        return
    details = {"request": task["request"], "context": json.loads(task["context"]), **cp,
               "metrics": {"calls": len(cp.get("actions", [])), "success": outcome == "completed"}}
    exp = repo.add("experiences", task_id=task["id"], agent_id=task["agent_id"], version_id=task["version_id"],
                   outcome=outcome, details=encode(details))
    SQLiteMemory(repo).save("episodic", f"{task['reference']} · {task['request']} · {outcome}", exp["id"])


def transition(repo, task, name, cp):
    key = task["id"]
    if name in NODES[:7]:
        enabled(repo, "master")
        member = repo.one("hotel_memberships", user_id=task["user_id"])
        require(member and member["role"] != "viewer", "Permessi del richiedente revocati")
    if name == "receive":
        repo.edit("tasks", key, state="running")
    elif name == "identify":
        require(cp["intent"] != "unknown", MISSING, 422)
    elif name == "retrieve":
        cp["memory_ids"] = [r["id"] for r in SQLiteMemory(repo).search(task["reference"])[:4]]
    elif name == "select":
        skill = repo.one("skills", intent=cp["intent"])
        require(skill, "Competenza mancante", 409)
        version = repo.one("skill_versions", skill_id=skill["id"], state="active")
        require(version, "Nessuna versione attiva", 409)
        require(not task["agent_id"] or task["agent_id"] == skill["agent_id"], "Agente non compatibile")
        require(version["id"] == cp["classified_version"], "Versione cambiata durante la selezione", 409)
        repo.edit("tasks", key, agent_id=skill["agent_id"], version_id=version["id"])
        cp.update(version=version["version"], skill=skill["name"])
    elif name == "plan":
        spec = Procedure.model_validate_json(repo.get("skill_versions", task["version_id"])["spec"])
        cp["plan"] = [s.model_dump(exclude_none=True) for s in spec.steps]
    elif name in ("authorize", "tools"):
        spec, state = authorize(repo, task)
        if state == "pending_approval":
            if not repo.one("approvals", task_id=key, state="pending"):
                repo.add("approvals", task_id=key, state="pending", reason=task["request"])
            repo.edit("tasks", key, state=state)
            return True
        if state != "running":
            repo.edit("tasks", key, state=state, result=encode(cp["plan"]))
            experience(repo, task, state, cp)
            return True
        if name == "tools":
            enabled(repo, "evaluation")
            cp["actions"] = execute(repo, task, spec)
            cp["result"] = cp["actions"][-1]
    elif name == "validate":
        require(cp["actions"] and cp["result"], "Risultato vuoto", 409)
        cp["validated"] = True
    elif name == "approval":
        cp["approved"] = bool(repo.one("approvals", task_id=key, state="approved"))
    elif name == "experience":
        cp["measured_calls"] = len(cp["actions"])
    elif name == "evaluate":
        outcome = "escalated" if cp["result"].get("decision") == "escalate" else "completed"
        cp["reflection"] = "Verifica con l’operatore" if outcome == "escalated" else "Verifiche superate"
        experience(repo, task, outcome, cp)
        repo.edit("tasks", key, state=outcome, result=encode(cp["result"]))
        repo.audit("task."+outcome, key)
    return False


class GraphState(TypedDict):
    index: int
    stopped: bool


def run_graph(step, start):
    from langgraph.graph import StateGraph, END
    graph = StateGraph(GraphState)
    for i in range(start, len(NODES)):
        name = NODES[i]
        graph.add_node(name, step)
        target = NODES[i+1] if i+1 < len(NODES) else END
        graph.add_conditional_edges(name, lambda state: state["stopped"], {True: END, False: target})
    graph.set_entry_point(NODES[start])
    graph.compile().invoke({"index": start, "stopped": False}, {"recursion_limit": len(NODES)+2})


def run_task(job):
    key, hotel = job["subject"], job["hotel_id"]
    with db.transaction(False) as store:
        start = store.tenant(hotel).one("task_executions", task_id=key)["stage"]
    if start >= len(NODES):
        return

    def step(state: GraphState) -> GraphState:
        i = state["index"]
        name = NODES[i]
        intent = None
        if name == "identify":
            with db.transaction(False) as store:
                repo = store.tenant(hotel)
                prompt = repo.get("tasks", key)["request"]
                specs = catalog(repo)
                versions = {row["intent"]: row["id"] for row in store.rows(
                    "SELECT v.id,s.intent FROM skill_versions v JOIN skills s "
                    "ON v.skill_id=s.id AND v.hotel_id=s.hotel_id WHERE v.hotel_id=? AND v.state='active'",
                    hotel,
                )}
            learned = learned_intent(prompt, specs)
            intent = learned or provider().classify(prompt, options(specs))
        with db.transaction() as store:
            repo = store.tenant(hotel)
            task = repo.get("tasks", key)
            execution = repo.one("task_executions", task_id=key)
            live = repo.get("scheduled_jobs", job["id"])
            if task["state"] not in ("queued", "running") or live["state"] != "running":
                return {"index": i, "stopped": True}
            require(live["lease"] == job["lease"] and execution["stage"] == i, "Checkpoint non corrente")
            if now() >= live["lease"]:
                raise Problem("Timeout task", 408)
            cp = json.loads(execution["checkpoint"])
            if intent is not None:
                cp["intent"] = intent
                cp["classified_version"] = versions.get(intent)
                cp["routing"] = "approved_expression" if learned else cfg.ai_provider
            stopped = transition(repo, task, name, cp)
            if stopped:
                repo.edit("scheduled_jobs", job["id"], state="completed", lease=None)
            repo.add("execution_steps", task_id=key, name=name, summary=encode(cp))
            repo.edit("task_executions", execution["id"], checkpoint=encode(cp), stage=i if stopped else i+1,
                      started=execution["started"] or now())
            return {"index": i+1, "stopped": stopped}

    run_graph(step, start)
