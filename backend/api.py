"""Domain routers translate validated requests to application services."""

from datetime import date
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Path, Query
from backend.auth import current_user, approver
from backend.schemas import (
    User,
    Draft,
    Decision,
    Page,
    Posture,
    Violation,
    QualityResult,
    Remediation,
    RemediationDetail,
    ChatQuestion,
    ChatAnswer,
    AgentRequest,
    AgentRun,
    OwnerSuggestion,
    ExceptionExpiryPage,
)
from backend import services as s
from backend import agent, rag

compliance = APIRouter(tags=["Compliance"], dependencies=[Depends(current_user)])
workflow = APIRouter(tags=["Workflow"])
RecordId = Annotated[int, Path(ge=1, le=9223372036854775807)]


@workflow.post("/agent-runs/{violation_id}", response_model=AgentRun, status_code=201)
def start_agent(
    violation_id: RecordId, body: AgentRequest, user: User = Depends(current_user)
):
    return agent.run(violation_id, body, user)


@workflow.get("/agent-runs/{ident}", response_model=AgentRun)
def agent_run(ident: RecordId, user: User = Depends(current_user)):
    return agent.get_run(ident)


@compliance.post("/chat", response_model=ChatAnswer)
def chat(body: ChatQuestion):
    return rag.answer(body.question.strip(), body.document_id)


@compliance.get("/posture", response_model=Posture)
def posture(
    account: str | None = None,
    team: str | None = None,
    rule: str | None = None,
    snapshot_date: date | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    group_by: Literal["account", "team", "rule"] = "account",
) -> dict:
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, "Start date must precede end date")
    return s.posture(account, team, rule, from_date, to_date, group_by, snapshot_date)


@compliance.get("/filters")
def filter_options() -> dict:
    return {
        "accounts": [
            r["account"]
            for r in s.query("SELECT DISTINCT account FROM resources ORDER BY account")
        ],
        "teams": [
            r["team"]
            for r in s.query(
                "SELECT DISTINCT team FROM resource_snapshots WHERE team IS NOT NULL ORDER BY team"
            )
        ],
        "rules": s.query("SELECT * FROM rules ORDER BY code"),
        "types": [
            r["type"]
            for r in s.query("SELECT DISTINCT type FROM resources ORDER BY type")
        ],
        "regions": [
            r["region"]
            for r in s.query("SELECT DISTINCT region FROM resources ORDER BY region")
        ],
        "dates": [
            r["snapshot_date"]
            for r in s.query(
                "SELECT snapshot_date FROM snapshots ORDER BY snapshot_date DESC"
            )
        ],
    }


@compliance.get("/violations", response_model=Page[Violation])
def violations(
    snapshot_date: date | None = None,
    account: str | None = None,
    team: str | None = None,
    rule: str | None = None,
    type: str | None = None,
    region: str | None = None,
    severity: Literal["HIGH", "MEDIUM", "LOW"] | None = None,
    search: str = Query("", max_length=120),
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
):
    return s.violations(locals(), page, page_size)


@compliance.get("/violations/{ident}", response_model=Violation)
def violation(ident: RecordId) -> dict:
    return s.violation(ident)


@compliance.get("/violations/{ident}/owner-suggestion", response_model=OwnerSuggestion)
def suggest_owner(ident: RecordId) -> dict:
    return s.owner_suggestion(ident)


@workflow.get("/exceptions/expiry", response_model=ExceptionExpiryPage)
def expiry(
    within_days: int = Query(7, ge=1, le=30),
    state: Literal["NOT_STARTED", "ACTIVE", "EXPIRING_SOON", "EXPIRED"] | None = None,
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(current_user),
):
    return s.exception_expiry(within_days, state, page, page_size)


@compliance.get("/quality", response_model=Page[QualityResult])
def quality(
    snapshot_date: date | None = None,
    check_name: str | None = None,
    passed: bool | None = None,
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(30, ge=1, le=100),
):
    parts, params = s.filters(
        locals(),
        {
            "snapshot_date": "snapshot_date",
            "check_name": "check_name",
            "passed": "passed",
        },
    )
    where = " AND ".join(parts) or "TRUE"
    return {
        "items": s.query(
            f"SELECT * FROM quality_results WHERE {where} ORDER BY snapshot_date DESC,check_name LIMIT %s OFFSET %s",
            [*params, page_size, (page - 1) * page_size],
        ),
        "total": s.query(
            f"SELECT count(*) AS n FROM quality_results WHERE {where}", params, True
        )["n"],
        "page": page,
        "page_size": page_size,
    }


@workflow.post(
    "/remediations/{violation_id}/draft", status_code=201, response_model=Remediation
)
def draft(
    violation_id: RecordId, body: Draft, user: User = Depends(current_user)
) -> dict:
    return s.make_draft(violation_id, body, user)


@workflow.get("/remediations", response_model=Page[Remediation])
def proposals(
    status: Literal["PENDING", "EXECUTED_SIMULATED", "GRANTED", "REJECTED"]
    | None = None,
    kind: Literal["FIX", "EXCEPTION"] | None = None,
    page: int = Query(1, ge=1, le=2147483647),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(current_user),
):
    parts, params = s.filters(locals(), {"status": "m.status", "kind": "m.kind"})
    where = " AND ".join(parts) or "TRUE"
    return {
        "items": s.query(
            f"""SELECT m.*,u.username AS requester, rr.rule_code,
        e.valid_until, CASE WHEN e.id IS NULL THEN NULL ELSE now()>=e.valid_from AND now()<e.valid_until END AS exception_active
        FROM remediations m JOIN users u ON u.id=m.requested_by JOIN rule_results rr ON rr.id=m.violation_id
        LEFT JOIN exceptions e ON e.remediation_id=m.id WHERE {where} ORDER BY m.id DESC LIMIT %s OFFSET %s""",
            [*params, page_size, (page - 1) * page_size],
        ),
        "total": s.query(
            f"SELECT count(*) AS n FROM remediations m WHERE {where}", params, True
        )["n"],
        "page": page,
        "page_size": page_size,
    }


@workflow.get("/remediations/{ident}", response_model=RemediationDetail)
def proposal(ident: RecordId, user: User = Depends(current_user)) -> dict:
    row = s.query("SELECT * FROM remediations WHERE id=%s", (ident,), True)
    if not row:
        raise HTTPException(404, "Proposal not found")
    row["audit"] = s.query(
        "SELECT a.*,u.username FROM audit_log a JOIN users u ON u.id=a.actor_id WHERE remediation_id=%s ORDER BY a.id",
        (ident,),
    )
    row["exception"] = s.query(
        "SELECT *,now()>=valid_from AND now()<valid_until AS active FROM exceptions WHERE remediation_id=%s",
        (ident,),
        True,
    )
    return row


@workflow.post("/remediations/{ident}/approve", response_model=Remediation)
def approve(ident: RecordId, body: Decision, user: User = Depends(approver)) -> dict:
    return s.decide(ident, body, user, True)


@workflow.post("/remediations/{ident}/reject", response_model=Remediation)
def reject(ident: RecordId, body: Decision, user: User = Depends(approver)) -> dict:
    return s.decide(ident, body, user, False)
