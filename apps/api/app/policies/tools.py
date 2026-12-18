from typing import get_args
from hashlib import sha256
import json
from app.core.common import require, encode
from app.schemas.actions import Tool, Params, Procedure
from app.integrations.mock import MockPMSConnector
from app.evaluation.effects import validate_effects

READ = {"search_reservation", "get_reservation", "check_room_availability",
        "check_housekeeping_schedule", "calculate_late_checkout_fee"}
RESTRICTED = {"send_simulated_guest_message", "record_late_checkout"}
TOOLS = set(get_args(Tool))
LATE = ["get_reservation", "check_room_availability", "check_housekeeping_schedule", "calculate_late_checkout_fee"]
GRANTS = {
    "reception": READ | {"check_in", "check_out", "assign_room", "record_late_checkout", "draft_guest_message"},
    "reservation": READ | {"update_reservation", "assign_room", "create_reservation"},
    "guest": READ | {"create_guest_request", "create_housekeeping_task", "create_maintenance_ticket",
                     "draft_guest_message", "send_simulated_guest_message"},
}


def risk(names):
    return "high" if RESTRICTED.intersection(names) else "low" if set(names) <= READ else "medium"


def enabled(repo, code):
    agent = repo.one("agents", code=code)
    require(agent and agent["implemented"] and agent["enabled"] and not repo.one("policies")["stopped"],
            "Agente sospeso o arresto di emergenza")
    if code in ("learning", "evaluation"):
        require(agent["autonomy"] >= 3, "Agente di servizio in sola osservazione")
    return agent


def allowed(repo, agent_id, tool):
    require(tool in TOOLS and repo.one("agent_tool_permissions", agent_id=agent_id, tool=tool),
            "Strumento non autorizzato")


def check_spec(repo, skill, spec: Procedure):
    for tool in spec.tools:
        allowed(repo, skill["agent_id"], tool)
    require(spec.intent == skill["intent"] and risk(spec.tools) == spec.risk, "Procedura incoerente", 422)
    if skill["intent"] == "late_checkout":
        require(spec.tools == LATE and all(s.when == "always" for s in spec.steps)
                and spec.success == "quote_or_escalation", "Verifiche obbligatorie mancanti", 422)
    else:
        require(spec.rule is None, "Regola non applicabile", 422)


def invoke(repo, tool: str, params: Params, token: str, task_id=None, agent_id=None, free_until=0):
    require(tool in TOOLS)
    if agent_id:
        allowed(repo, agent_id, tool)
    fingerprint = sha256(encode([tool, params.model_dump(mode="json"), free_until]).encode()).hexdigest()
    old = repo.one("tool_calls", token=token)
    if old:
        require(old["fingerprint"] == fingerprint, "Chiave riutilizzata con parametri diversi", 409)
        return old
    result = MockPMSConnector(repo).call(tool, params, free_until)
    call = repo.add("tool_calls", task_id=task_id, tool=tool, token=token, fingerprint=fingerprint,
                    result=encode(result))
    repo.audit("tool." + tool, call["id"])
    return call


def execute(repo, task, spec: Procedure):
    params = Params.model_validate_json(task["context"])
    if "reservation" in spec.preconditions and "create_reservation" not in spec.tools:
        require(repo.one("reservations", reference=params.reference), "Prenotazione inesistente", 404)
    if "availability" in spec.preconditions:
        require(MockPMSConnector(repo).facts(params.reference, params.hour)[2]["available"],
                "Verifica con l’operatore", 409)
    calls = []
    for i, step in enumerate(spec.steps):
        if step.when != "always":
            facts = MockPMSConnector(repo).facts(params.reference, params.hour)[2]
            if not {"loyal": facts["loyal"], "standard": not facts["loyal"],
                    "available": facts["available"], "blocked": not facts["available"]}[step.when]:
                continue
        args = params.model_copy(update={"body": step.body}) if step.body else params
        call = invoke(repo, step.tool, args, f"task:{task['id']}:{i}", task["id"],
                      task["agent_id"], spec.rule.free_until if spec.rule else 0)
        calls.append({"tool": step.tool, **json.loads(call["result"])})
    require(calls, "Nessuna condizione applicabile", 409)
    validate_effects(repo, spec, params, calls)
    return calls
