"""Validated HTTP contracts; credentials never appear in response models."""

from datetime import date, datetime
from typing import Generic, Literal, TypeVar
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class User(BaseModel):
    id: int
    username: str
    role: Literal["engineer", "approver"]
    active: bool


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["FIX", "EXCEPTION"] = "FIX"
    note: str = Field(default="", max_length=2000)
    value: str | None = Field(default=None, max_length=120)
    owner: str | None = Field(default=None, max_length=120)
    controls: str | None = Field(default=None, max_length=2000)
    valid_from: datetime | None = None
    valid_until: datetime | None = None

    @model_validator(mode="after")
    def dates(self):
        if self.kind == "EXCEPTION":
            if not all(
                [
                    self.note.strip(),
                    self.owner and self.owner.strip(),
                    self.controls and self.controls.strip(),
                    self.valid_from,
                    self.valid_until,
                ]
            ):
                raise ValueError("Exception needs owner, reason, controls and dates")
            if self.valid_from.tzinfo is None or self.valid_until.tzinfo is None:
                raise ValueError("Exception dates must include timezone")
            seconds = (self.valid_until - self.valid_from).total_seconds()
            if not 0 < seconds <= 30 * 86400:
                raise ValueError("Exception must last at most 30 days")
        return self


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reason: str = Field(min_length=1, max_length=2000)


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class Violation(BaseModel):
    id: int
    rule_code: str
    title: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    section: str
    status: Literal["FAIL"]
    resource_id: str
    type: str
    account: str
    region: str
    snapshot_date: date
    owner: str | None
    team: str | None
    environment: str | None
    cost_center: str | None
    project: str | None
    data_classification: str | None
    encrypted: bool | None
    public_access: bool
    last_used: date
    tags: dict[str, str]


class OwnerSuggestion(BaseModel):
    suggested_owner: str | None
    basis: str
    historical_matches: int
    requires_confirmation: bool = True


class ExceptionExpiry(BaseModel):
    id: int
    remediation_id: int
    resource_id: str
    rule_code: str
    owner: str
    valid_from: datetime
    valid_until: datetime
    state: Literal["NOT_STARTED", "ACTIVE", "EXPIRING_SOON", "EXPIRED"]


class ExceptionExpiryPage(Page[ExceptionExpiry]):
    counts: dict[str, int]


class DailyScore(BaseModel):
    day: date
    passed: int
    failed: int
    not_applicable: int
    score: float | None


class GroupScore(BaseModel):
    name: str
    passed: int
    failed: int
    score: float | None


class Posture(BaseModel):
    latest: DailyScore | None
    trend: list[DailyScore]
    groups: list[GroupScore]
    group_by: Literal["account", "team", "rule"]


class QualityResult(BaseModel):
    id: int
    snapshot_date: date
    check_name: str
    passed: bool
    detail: str
    checked_at: datetime


class Citation(BaseModel):
    document_id: str
    section: str
    source_revision: int
    excerpt: str


class ChatQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=500)
    document_id: Literal["tagging", "governance", "exceptions"] | None = None

    @model_validator(mode="after")
    def nonblank(self):
        if len(self.question.strip()) < 3:
            raise ValueError("Question must contain at least three characters")
        return self


class ChatAnswer(BaseModel):
    answer: str
    supported: bool
    citations: list[Citation]


class Remediation(BaseModel):
    id: int
    violation_id: int
    requested_by: int
    decided_by: int | None
    kind: Literal["FIX", "EXCEPTION"]
    status: Literal["PENDING", "EXECUTED_SIMULATED", "GRANTED", "REJECTED"]
    proposal: dict
    citations: list[Citation]
    simulation_result: dict | None
    reason: str | None
    created_at: datetime
    decided_at: datetime | None
    requester: str | None = None
    rule_code: str | None = None
    valid_until: datetime | None = None
    exception_active: bool | None = None


class RemediationDetail(Remediation):
    audit: list[dict]
    exception: dict | None


class AgentRequest(Draft):
    pass


class AgentRun(BaseModel):
    id: int
    violation_id: int
    requested_by: int
    status: str
    trace: list[dict]
    recommendation: dict | None
    remediation_id: int | None
    created_at: datetime
    finished_at: datetime | None

