import json
from app.core.common import require, uid, encode, Problem
from app.core.config import cfg
from app.evaluation.routing import compare_expressions
from app.evaluation.effects import REQUIRED
from app.policies.tools import enabled, check_spec, execute
from app.schemas.actions import Params, Procedure
from datetime import date
from app.skills.registry import state, deploy


def cases(repo, base, target, fee):
    # Rebuild a previously observed situation from non-identifying facts only.
    prior = None
    if base:
        for record in repo.all("experiences", version_id=base["id"], outcome="completed", limit=20):
            details = json.loads(record["details"])
            actions = details.get("actions", [])
            if actions and "loyal" in actions[0] and "hour" in actions[-1]:
                prior = (actions[-1]["hour"], actions[0]["loyal"])
                break
    edge = target or 14
    scenarios = [
        (13, False, "", fee, "standard"),
        (edge, True, "", fee, "boundary"),
        (18, True, "", fee, "late"),
        (12, True, "arrival", fee, "occupancy"),
        (13, True, "cleaning", fee, "service"),
        (edge + 1, True, "", fee, "after"),
        (max(12, edge - 1), True, "", 42 if fee != 42 else 35, "different_rate"),
    ]
    if prior:
        scenarios.append((*prior, "", fee, "experience"))
    for hour, loyal, obstacle, rate, source in scenarios:
        yield {"hour": hour, "loyal": loyal, "obstacle": obstacle, "rate": rate, "source": source,
               "expected": None if obstacle else 0 if loyal and hour <= target else rate}


def replay(repo, skill, spec, case):
    # All fixture data, PMS mutations, calls and audit rows are rolled back together.
    repo.db.execute("SAVEPOINT scenario")
    try:
        repo.edit("policies", repo.one("policies")["id"], fee=case["rate"])
        suffix = uid()[:8].upper()
        kind = repo.one("room_types")
        room = repo.add("rooms", number=suffix, type_id=kind["id"], state="ready")
        guest = repo.add("guests", name="Test", loyal=int(case["loyal"]))
        fields = dict(room_id=room["id"], guest_id=guest["id"], state="checked_in" if "check_out" in spec.tools else "confirmed")
        if "create_reservation" not in spec.tools:
            repo.add("reservations", reference=suffix, arrival="2040-01-02", departure="2040-01-04", **fields)
        if case["obstacle"] == "arrival":
            repo.add("reservations", reference=suffix+"B", arrival="2040-01-04",
                     departure="2040-01-06", **(fields | {"state": "confirmed"}))
        if case["obstacle"] == "cleaning":
            repo.add("housekeeping_tasks", room_id=room["id"], scheduled="2040-01-04", body="Test", state="open")
        args = Params(reference=suffix, hour=case["hour"], body="Test", status="ready")
        if set(spec.tools) & {"create_reservation", "update_reservation", "assign_room", "update_room_status"}:
            args = args.model_copy(update={"room": suffix})
            args.departure = date(2040, 1, 5)
            args.arrival = date(2040, 1, 2)
            args.guest_id = guest["id"]
        task = repo.add("tasks", request="Test", reference=suffix, priority=0, state="running", agent_id=skill["agent_id"],
                        context=encode(args.model_dump(mode="json")), user_id=repo.one("hotel_memberships")["user_id"],
                        token=uid())
        if all(step.when != "always" for step in spec.steps):
            conditions = {"loyal": case["loyal"], "standard": not case["loyal"],
                          "available": not case["obstacle"], "blocked": bool(case["obstacle"])}
            if not any(conditions[step.when] for step in spec.steps):
                try:
                    execute(repo, task, spec)
                except Problem as exc:
                    permitted_skip = spec.intent not in REQUIRED and exc.detail == "Nessuna condizione applicabile"
                    return permitted_skip, exc.detail
                return False, "Unexpected action"
        if spec.intent == "change_booking" and case["obstacle"] == "arrival":
            original = repo.one("reservations", reference=suffix)
            try:
                execute(repo, task, spec)
            except Problem as exc:
                unchanged = repo.one("reservations", reference=suffix) == original
                return unchanged and exc.detail == "Camera non disponibile", exc.detail
            return False, "Conflitto non rilevato"
        actions = execute(repo, task, spec)
        if spec.intent == "late_checkout":
            result = actions[-1]
            return result["fee"] == case["expected"] and result["decision"] == (
                "escalate" if case["obstacle"] else "quote"), result
        expected = [s.tool for s in spec.steps if s.when == "always" or
                    s.when == ("loyal" if case["loyal"] else "standard") or
                    s.when == ("blocked" if case["obstacle"] else "available")]
        return [r["tool"] for r in actions] == expected, [r["tool"] for r in actions]
    except Problem as exc:
        return False, exc.detail
    finally:
        repo.db.execute("ROLLBACK TO scenario")
        repo.db.execute("RELEASE scenario")


def evaluate(repo, key):
    enabled(repo, "evaluation")
    row = repo.get("skill_versions", key)
    require(row["state"] in ("draft", "candidate"), "Stato versione non valido", 409)
    skill = repo.get("skills", row["skill_id"])
    spec = Procedure.model_validate_json(row["spec"])
    check_spec(repo, skill, spec)
    state(repo, row, "testing")
    base = repo.one("skill_versions", skill_id=skill["id"], state="active")
    require((base["version"] if base else None) == row["baseline"], "Baseline cambiata", 409)
    old = Procedure.model_validate_json(base["spec"]) if base else None
    run = repo.one("optimization_runs", version_id=key)
    experiment = json.loads(run["report"]) if run else {}
    target = experiment.get("target", old.rule.free_until if old and old.rule else 0)
    tests = list(cases(repo, base, target, repo.one("policies")["fee"]))
    if spec.intent != "late_checkout":
        tests = [tests[i] for i in (0, 1, 3)]
    report = []
    for case in tests:
        repo.add("skill_test_cases", version_id=key, split="evaluation", sample=encode(case))
        ok, result = replay(repo, skill, spec, case)
        before = replay(repo, skill, old, case)[0] if old else None
        report.append({"case": case, "passed": ok, "before": before, "actual": result})
    if run and run["method"] == "intent":
        report.extend(compare_expressions(repo, key, spec, experiment["added"]))
    score = sum(t["passed"] for t in report)/len(report)
    previous = sum(t["before"] for t in report)/len(report) if old else None
    passed = score == 1 and not any(t["before"] and not t["passed"] for t in report)
    if run:
        passed = passed and score > previous
    repo.add("skill_evaluations", version_id=key, score=score, previous=previous,
             passed=int(passed), report=encode(report))
    if not passed:
        return state(repo, row, "rejected")
    row = state(repo, row, "validated")
    if (cfg.learning_auto_promotion and run and run["method"] != "intent" and spec.risk == "low" and skill["autonomy"] == 4
            and repo.get("agents", skill["agent_id"])["autonomy"] == 4):
        return deploy(repo, row, automatic=True)
    repo.add("approvals", version_id=key, state="pending", reason=f"{skill['name']} · v{row['version']}")
    return state(repo, row, "pending_approval")
