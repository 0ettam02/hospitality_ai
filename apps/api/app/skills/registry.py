from app.agents.routing import catalog, verify_routes
from app.core.common import require, encode
from app.core.config import cfg
from app.memory.store import SQLiteMemory
from app.policies.tools import check_spec
from app.schemas.actions import Procedure


def state(repo, version, status):
    repo.audit("skill."+status, version["id"])
    return repo.edit("skill_versions", version["id"], state=status)


def draft(repo, skill, spec: Procedure, *, from_feedback=False):
    check_spec(repo, skill, spec)
    require(len(spec.steps) <= cfg.ai_max_tool_calls, "Budget strumenti superato", 422)
    active = repo.one("skill_versions", skill_id=skill["id"], state="active")
    prior = Procedure.model_validate_json(active["spec"]).expressions if active else []
    require(from_feedback or prior == spec.expressions,
            "Le frasi si insegnano dalle esperienze non riconosciute", 422)
    verify_routes(catalog(repo) | {spec.intent: spec})
    previous = repo.all("skill_versions", skill_id=skill["id"], order="version DESC", limit=1)
    version = repo.add("skill_versions", skill_id=skill["id"], version=previous[0]["version"]+1 if previous else 1,
                       baseline=active["version"] if active else None, state="draft", spec=encode(spec.model_dump()))
    repo.audit("skill.draft", version["id"])
    return version


def deploy(repo, version, rollback=False, automatic=False):
    skill = repo.get("skills", version["skill_id"])
    spec = Procedure.model_validate_json(version["spec"])
    check_spec(repo, skill, spec)
    verify_routes(catalog(repo) | {spec.intent: spec})
    current = repo.one("skill_versions", skill_id=skill["id"], state="active")
    require(not repo.one("policies")["stopped"])
    if rollback:
        require(current and version["state"] == "deprecated" and version["version"] < current["version"],
                "Ripristino non applicabile", 409)
    else:
        test = repo.one("skill_evaluations", version_id=version["id"])
        require(test and test["passed"] and version["state"] in ("pending_approval", "validated"),
                "Validazione necessaria", 409)
        require((current["version"] if current else None) == version["baseline"], "Baseline cambiata", 409)
        if automatic:
            run = repo.one("optimization_runs", version_id=version["id"])
            require(run and run["method"] in ("deterministic", "gepa"))
            require(cfg.learning_auto_promotion and spec.risk == "low" and skill["autonomy"] == 4
                    and repo.get("agents", skill["agent_id"])["autonomy"] == 4 and test["previous"] is not None
                    and test["score"] > test["previous"] and test["score"] == 1)
        else:
            require(repo.one("approvals", version_id=version["id"], state="approved"), "Approvazione necessaria")
    # Other approvals were evaluated against the previous baseline and can no longer be used.
    for competing in repo.all("skill_versions", skill_id=skill["id"], state="pending_approval"):
        if competing["id"] == version["id"]:
            continue
        pending = repo.one("approvals", version_id=competing["id"], state="pending")
        if pending:
            repo.edit("approvals", pending["id"], state="cancelled")
            repo.audit("approval.stale", pending["id"])
        state(repo, competing, "rejected")
    if current:
        state(repo, current, "rolled_back" if rollback else "deprecated")
    SQLiteMemory(repo).save("procedural", f"{skill['name']} v{version['version']} · {spec.expected}", version["id"])
    return state(repo, version, "active")


def decide(repo, key, accept):
    item = repo.get("approvals", key)
    require(item["state"] == "pending", "Già deciso", 409)
    status = "approved" if accept else "rejected"
    row = repo.edit("approvals", key, state=status, decided_by=repo.actor)
    repo.audit("approval."+status, key)
    if item["version_id"]:
        version = repo.get("skill_versions", item["version_id"])
        if accept:
            deploy(repo, version)
        else:
            state(repo, version, "rejected")
    else:
        task = repo.get("tasks", item["task_id"])
        require(task["state"] == "pending_approval", "Attività non più in attesa", 409)
        repo.edit("tasks", task["id"], state="queued" if accept else "rejected")
        if accept:
            repo.enqueue("task", task["id"], task["priority"])
    return row
