from typing import Literal
from pydantic import Field, BaseModel, ConfigDict
from app.auth.security import Role
from app.schemas.actions import Strict, Rule, Text


class Readiness(BaseModel):
    database: bool
    fts5: bool
    worker: bool
    provider: str
    model: str
    available: bool
    ready: bool


class Row(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    hotel_id: str
    created_at: str


class Job(Row):
    kind: str
    subject: str
    state: str
    attempts: int
    error: str | None


class Task(Row):
    request: str
    reference: str
    state: str
    priority: int
    agent_id: str | None
    version_id: str | None
    result: str | None
    error: str | None


class Version(Row):
    skill_id: str
    version: int
    state: str
    spec: str


class Hotel(BaseModel):
    id: str
    name: str
    role: Role


class Policy(Strict):
    stopped: bool | None = None
    assisted: bool | None = None
    fee: int | None = Field(None, ge=1, le=500)
    name: Text | None = None


class Change(Strict):
    enabled: bool | None = None
    autonomy: int | None = Field(None, ge=0, le=4)


class UserRole(Strict):
    role: Literal["hotel_admin", "operator", "viewer"]


class Decision(Strict):
    accept: bool


class Selection(Strict):
    version_id: str


class Feedback(Strict):
    task_id: str
    rule: Rule


class MissingIntent(BaseModel):
    task_id: str
    phrase: str
    occurrences: int
    last_seen: str
    pending: bool


class IntentFeedback(Strict):
    task_id: str
    skill_id: str
    reason: Text


class Control(Strict):
    state: Literal["running", "paused", "stopped"]


class Note(Strict):
    body: Text


class Guest(Strict):
    name: Text
    loyal: bool = False


class Trend(BaseModel):
    day: str
    completed: int
    failed: int


class Analytics(BaseModel):
    active_agents: int
    skills: int
    cycles: int
    states: dict[str, int]
    success: float | None
    trend: list[Trend]
    pending: int
