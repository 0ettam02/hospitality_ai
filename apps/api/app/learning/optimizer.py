import json
from collections import Counter
from app.core.common import encode, require
from app.core.config import cfg
from app.integrations.mock import quote
from app.learning.intent import awaiting, propose_expressions
from app.policies.tools import enabled
from app.schemas.actions import Procedure, Rule
from app.skills.registry import draft, state


def analyze(repo):
    errors = Counter()
    wins = Counter()
    for exp in repo.all("experiences"):
        details = json.loads(exp["details"])
        if exp["outcome"] == "completed":
            wins[details.get("skill", "Altro")] += 1
        else:
            errors[details.get("error", exp["outcome"])] += 1
    return {"errors": dict(errors), "successes": dict(wins),
            "missing": errors.get("Nessuna competenza per la richiesta", 0),
            "pending": len(repo.all("feedback", applied=0))}


def train(fee, target):
    return [{"hour": hour, "loyal": loyal, "available": True,
             "expected": 0 if loyal and hour <= target else fee}
            for hour in range(12, 18) for loyal in (False, True)]


def score(samples, fee, threshold):
    return sum(quote(fee, x["loyal"], x["hour"], threshold, x["available"])["fee"] == x["expected"]
               for x in samples)/len(samples)


def fee_corrections(repo, skill_id):
    return [row for row in repo.all("feedback", skill_id=skill_id, applied=0)
            if "free_until" in json.loads(row["correction"])]


def prepare_gepa(repo):
    enabled(repo, "learning")
    skill_id = repo.one("skills", intent="late_checkout")["id"]
    pending = fee_corrections(repo, skill_id)
    require(pending and not awaiting(repo, skill_id), "Serve una correzione tariffaria in attesa", 409)
    change = pending[0]
    rule = Rule.model_validate_json(change["correction"])
    return change["id"], train(repo.one("policies")["fee"], rule.free_until)


def optimize(repo, cycle_id, method="deterministic", proposal=None):
    enabled(repo, "learning")
    report = analyze(repo)
    changes = []
    for skill in repo.all("skills", intent="late_checkout"):
        if awaiting(repo, skill["id"]):
            continue
        pending = fee_corrections(repo, skill["id"])
        if not pending:
            continue
        base = repo.one("skill_versions", skill_id=skill["id"], state="active")
        spec = Procedure.model_validate_json(base["spec"])
        correction = Rule.model_validate_json(pending[0]["correction"])
        target = correction.free_until
        fee = repo.one("policies")["fee"]
        samples = train(fee, target)
        old = spec.rule.free_until if spec.rule else 0
        candidates = list(dict.fromkeys([target, old, 0, 12, 13, 14, 15, 16]))[:cfg.ai_max_iterations]
        scores = {n: score(samples, fee, n) for n in candidates}
        if method == "gepa":
            require(proposal and proposal[0] == pending[0]["id"], "Correzione cambiata", 409)
            best = proposal[1]
            require(best in scores and scores[best] == 1, "GEPA non ha prodotto una soglia valida", 422)
        else:
            best = max(scores, key=scores.get)
        if old != best:
            spec.rule = Rule(free_until=best, reason=correction.reason)
            version = state(repo, draft(repo, skill, spec), "learning")
            for sample in samples:
                repo.add("skill_test_cases", version_id=version["id"], split="train", sample=encode(sample))
            repo.add("optimization_runs", version_id=version["id"], method=method,
                     report=encode({"scores": scores, "selected": best, "target": target,
                                    "feedback": pending[0]["id"], "cycle": cycle_id}))
            state(repo, version, "candidate")
            repo.enqueue("evaluate", version["id"])
            changes.append(version["id"])
        for row in pending:
            repo.edit("feedback", row["id"], applied=1)
    if method == "deterministic":
        changes.extend(propose_expressions(repo, cycle_id))
    repo.edit("learning_cycles", cycle_id, state="completed", report=encode(report | {"candidates": changes}))
    repo.audit("learning.completed", cycle_id)
