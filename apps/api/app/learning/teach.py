from typing import Literal
from pydantic import Field
from app.core.common import require, encode, uid
from app.core.config import cfg
from app.policies.tools import invoke, enabled, GRANTS, allowed, risk, LATE, RESTRICTED
from app.schemas.actions import Strict, Text, Reference, Params, Step, Rule, Procedure, Condition
from app.skills.registry import draft, state


class Lesson(Strict):
    goal: Text
    department: Literal["reception", "reservation", "guest"]
    reference: Reference
    skill_id: str | None = None


class DemonstrationAction(Strict):
    action: Step
    params: Params
    reason: Text
    token: str = Field(min_length=8, max_length=80)


class Annotation(Strict):
    when: Condition
    reason: Text


class RecordedStep(Strict):
    id: str
    action: Step
    reason: str
    result: str


class Finish(Strict):
    rule: Rule | None = None
    exception: Text = "Interrompi in caso di conflitto"
    trigger: Text


def start(repo, data):
    agent = enabled(repo, data.department)
    require(agent["code"] in GRANTS)
    if data.skill_id:
        require(repo.get("skills", data.skill_id)["agent_id"] == agent["id"])
    return repo.add("demonstrations", goal=data.goal, reference=data.reference, agent_id=agent["id"],
                    skill_id=data.skill_id, state="recording", user_id=repo.actor)


def recording(repo, key):
    demo = repo.get("demonstrations", key)
    require(demo["state"] == "recording" and demo["user_id"] == repo.actor)
    return demo


def details(repo, key):
    require(repo.get("demonstrations", key)["user_id"] == repo.actor)
    rows = repo.db.rows(
        "SELECT s.id,s.action,s.reason,c.result FROM demonstration_steps s "
        "JOIN tool_calls c ON s.hotel_id=c.hotel_id AND s.call_id=c.id "
        "WHERE s.hotel_id=? AND s.demo_id=? ORDER BY s.created_at", repo.hotel, key,
    )
    return [RecordedStep(**(row | {"action": Step.model_validate_json(row["action"])})) for row in rows]


def is_late(repo, demo):
    return demo["skill_id"] and repo.get("skills", demo["skill_id"])["intent"] == "late_checkout"


def annotate(repo, key, step_id, data):
    demo = recording(repo, key)
    row = repo.get("demonstration_steps", step_id)
    require(row["demo_id"] == key, "Passaggio non trovato", 404)
    require(not is_late(repo, demo) or data.when == "always", "Controllo obbligatorio", 422)
    action = Step.model_validate_json(row["action"])
    action.when = data.when
    repo.audit("demonstration.annotated", step_id)
    return repo.edit("demonstration_steps", step_id, action=encode(action.model_dump()), reason=data.reason)


def cancel(repo, key):
    recording(repo, key)
    repo.audit("demonstration.cancelled", key)
    return repo.edit("demonstrations", key, state="cancelled")


def record(repo, key, data):
    demo = recording(repo, key)
    require(data.params.reference == demo["reference"])
    enabled(repo, repo.get("agents", demo["agent_id"])["code"])
    allowed(repo, demo["agent_id"], data.action.tool)
    if data.action.tool in RESTRICTED:
        require(repo.one("hotel_memberships", user_id=repo.actor)["role"] in ("platform_admin", "hotel_admin"))
    token = "lesson:" + key + ":" + data.token
    if not repo.one("tool_calls", token=token):
        count = len(repo.all("demonstration_steps", demo_id=key))
        require(count < min(cfg.ai_max_tool_calls, 20), "Budget passaggi esaurito", 422)
        if is_late(repo, demo):
            require(count < len(LATE) and data.action.tool == LATE[count] and data.action.when == "always",
                    "Esegui le verifiche di late check-out nell’ordine previsto", 422)
    args = data.params.model_copy(update={"body": data.action.body or data.params.body})
    call = invoke(repo, data.action.tool, args, token, agent_id=demo["agent_id"])
    old = repo.one("demonstration_steps", demo_id=key, call_id=call["id"])
    if old:
        require(old["action"] == encode(data.action.model_dump()) and old["reason"] == data.reason,
                "Chiave riutilizzata per un passaggio diverso", 409)
    step = old or repo.add("demonstration_steps", demo_id=key, action=encode(data.action.model_dump()),
                           reason=data.reason, call_id=call["id"])
    return {"step": step, "result": call["result"]}


def finish(repo, key, data):
    demo = recording(repo, key)
    require(cfg.learning_enabled and repo.one("policies")["learning"] == "running", "Apprendimento sospeso", 409)
    enabled(repo, "learning")
    steps = [Step.model_validate_json(row["action"]) for row in
             repo.all("demonstration_steps", demo_id=key, order="created_at")]
    require(steps, "Registra almeno un passaggio", 422)
    require(len(steps) <= cfg.ai_max_tool_calls, "Budget strumenti superato", 422)
    if demo["skill_id"]:
        skill = repo.get("skills", demo["skill_id"])
    else:
        skill = repo.add("skills", agent_id=demo["agent_id"], name=demo["goal"],
                         intent="custom_"+uid()[:8], autonomy=2)
    if skill["intent"] == "late_checkout":
        require(data.rule and data.rule.free_until >= 12 and [step.tool for step in steps] == LATE,
                "Completa le quattro verifiche e indica la soglia fedeltà", 422)
        repo.add("feedback", skill_id=skill["id"], demo_id=key, correction=encode(data.rule.model_dump()))
        job = cycle(repo)
    else:
        names = [s.tool for s in steps]
        current = repo.one("skill_versions", skill_id=skill["id"], state="active")
        expressions = Procedure.model_validate_json(current["spec"]).expressions if current else []
        spec = Procedure(trigger=data.trigger, intent=skill["intent"], expressions=expressions,
                         steps=steps, expected=demo["goal"],
                         exception=data.exception, risk=risk(names))
        version = state(repo, draft(repo, skill, spec), "candidate")
        job = repo.enqueue("evaluate", version["id"])
    repo.edit("demonstrations", key, state="completed", skill_id=skill["id"])
    repo.audit("demonstration.completed", key)
    return job


def cycle(repo):
    require(cfg.learning_enabled and repo.one("policies")["learning"] == "running", "Apprendimento sospeso", 409)
    row = repo.add("learning_cycles", state="queued")
    return repo.enqueue("learn", row["id"])
