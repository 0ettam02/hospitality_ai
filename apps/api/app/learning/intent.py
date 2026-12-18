"""Generate versioned, hotel-specific triggers from operator-labelled failures."""
import json
from app.agents.provider import Deterministic
from app.agents.routing import MISSING, catalog, expression, learned_intent, options
from app.core.common import encode, require, Problem
from app.core.config import cfg
from app.policies.tools import enabled
from app.skills.registry import draft, state


def awaiting(repo, skill_id):
    return repo.db.first(
        "SELECT id FROM skill_versions WHERE hotel_id=? AND skill_id=? "
        "AND state IN ('candidate','testing','validated','pending_approval') LIMIT 1",
        repo.hotel, skill_id,
    )


def missing(repo):
    specs = catalog(repo)
    groups = {}
    failed = repo.db.rows(
        "SELECT t.id,t.request,t.created_at FROM tasks t JOIN experiences e "
        "ON t.id=e.task_id AND t.hotel_id=e.hotel_id WHERE t.hotel_id=? "
        "AND t.state='failed' AND t.error=? ORDER BY t.created_at DESC LIMIT 500",
        repo.hotel, MISSING,
    )
    for task in failed:
        try:
            phrase = expression(task["request"])
        except Problem:
            continue
        if learned_intent(phrase, specs):
            continue
        group = groups.setdefault(phrase, {
            "task_id": task["id"], "phrase": phrase, "occurrences": 0, "last_seen": task["created_at"],
            "pending": False,
        })
        group["occurrences"] += 1
    for row in repo.all("feedback", applied=0):
        phrase = json.loads(row["correction"]).get("phrase")
        if phrase in groups:
            groups[phrase]["pending"] = True
    for row in repo.db.rows(
        "SELECT v.spec FROM skill_versions v WHERE hotel_id=? AND state IN ('candidate','pending_approval')",
        repo.hotel,
    ):
        for phrase in json.loads(row["spec"]).get("expressions", []):
            if phrase in groups:
                groups[phrase]["pending"] = True
    return sorted(groups.values(), key=lambda item: -item["occurrences"])


def label_failure(repo, body):
    task = repo.get("tasks", body.task_id)
    skill = repo.get("skills", body.skill_id)
    require(task["state"] == "failed" and task["error"] == MISSING and
            repo.one("experiences", task_id=task["id"], outcome="failed"),
            "Serve una richiesta non riconosciuta", 409)
    specs = catalog(repo)
    require(skill["intent"] in specs, "Competenza inattiva", 409)
    enabled(repo, repo.get("agents", skill["agent_id"])["code"])
    phrase = expression(task["request"])
    require(learned_intent(phrase, specs) is None and
            Deterministic().classify(phrase, options(specs)) == "unknown",
            "Frase già riconosciuta dal catalogo", 409)
    require(any(x["phrase"] == phrase and not x["pending"] for x in missing(repo)),
            "Caso già in esame oppure non più disponibile", 409)
    require(len(specs[skill["intent"]].expressions) < 32, "Limite frasi raggiunto", 409)
    data = {"kind": "intent", "phrase": phrase, "reason": body.reason}
    feedback = repo.add("feedback", skill_id=skill["id"], task_id=task["id"], correction=encode(data))
    repo.audit("feedback.intent", feedback["id"])
    return feedback


def propose_expressions(repo, cycle_id):
    specs = catalog(repo)
    groups = {}
    for row in repo.all("feedback", applied=0, order="created_at"):
        data = json.loads(row["correction"])
        if data.get("kind") == "intent":
            groups.setdefault(row["skill_id"], []).append((row, data["phrase"]))
    changes = []
    for skill_id, pending in groups.items():
        skill = repo.get("skills", skill_id)
        if awaiting(repo, skill_id) or skill["intent"] not in specs:
            continue
        spec = specs[skill["intent"]].model_copy(deep=True)
        budget = min(32 - len(spec.expressions), cfg.ai_max_iterations)
        additions = []
        for feedback, phrase in pending[:budget]:
            if learned_intent(phrase, specs) or Deterministic().classify(phrase, options(specs)) != "unknown":
                repo.edit("feedback", feedback["id"], applied=1)
                repo.audit("feedback.superseded", feedback["id"])
                continue
            additions.append((feedback, phrase))
        if not additions:
            continue
        spec.expressions.extend(phrase for _, phrase in additions)
        row = state(repo, draft(repo, skill, spec, from_feedback=True), "learning")
        for feedback, phrase in additions:
            sample = {"expression": phrase, "expected": skill["intent"]}
            repo.add("skill_test_cases", version_id=row["id"], split="train", sample=encode(sample))
            repo.edit("feedback", feedback["id"], applied=1)
        report = {"cycle": cycle_id, "feedback": [f["id"] for f, _ in additions],
                  "added": [phrase for _, phrase in additions]}
        repo.add("optimization_runs", version_id=row["id"], method="intent", report=encode(report))
        state(repo, row, "candidate")
        repo.enqueue("evaluate", row["id"])
        changes.append(row["id"])
    return changes
