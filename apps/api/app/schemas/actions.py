from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, AfterValidator
from app.core.common import safe

Text = Annotated[str, Field(min_length=1, max_length=500), AfterValidator(safe)]
Reference = Annotated[str, Field(pattern=r"^[A-Z0-9-]{2,18}$")]
Tool = Literal[
    "search_reservation", "get_reservation", "check_room_availability", "create_reservation",
    "update_reservation", "assign_room", "update_room_status", "check_housekeeping_schedule",
    "create_housekeeping_task", "calculate_late_checkout_fee", "create_maintenance_ticket",
    "draft_guest_message", "send_simulated_guest_message", "check_in", "check_out", "create_guest_request",
    "record_late_checkout"
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Params(Strict):
    reference: Reference
    room: str | None = Field(None, pattern=r"^[A-Za-z0-9-]{1,10}$")
    guest_id: str | None = Field(None, max_length=36)
    arrival: date | None = None
    departure: date | None = None
    hour: int = Field(14, ge=12, le=18)
    body: Text | None = None
    status: Literal["ready", "cleaning", "blocked"] | None = None


class Action(Strict):
    tool: Tool
    params: Params
    token: str = Field(min_length=8, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")


class TaskInput(Params):
    request: Text
    priority: int = Field(1, ge=0, le=3)
    token: str = Field(min_length=8, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    agent_id: str | None = None


Condition = Literal["always", "loyal", "standard", "available", "blocked"]


class Step(Strict):
    tool: Tool
    when: Condition = "always"
    body: Text | None = None


class Rule(Strict):
    free_until: int = Field(0, ge=0, le=16)
    reason: Text


class Procedure(Strict):
    trigger: Text
    expressions: list[Text] = Field(default_factory=list, max_length=32)
    intent: Text
    inputs: list[Literal["reference", "hour", "body", "arrival", "departure", "room", "guest_id", "status"]] = ["reference"]
    preconditions: list[Literal["reservation", "availability"]] = ["reservation"]
    steps: list[Step] = Field(min_length=1, max_length=20)
    rule: Rule | None = None
    expected: Text
    success: Literal["all_executed", "quote_or_escalation"] = "all_executed"
    failure: Literal["stop_and_report"] = "stop_and_report"
    exception: Text = "Interrompi in caso di conflitto"
    escalation: Literal["operator"] = "operator"
    risk: Literal["low", "medium", "high"] = "medium"

    @property
    def tools(self):
        return [step.tool for step in self.steps]
