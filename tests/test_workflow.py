"""DB integration: set RUN_DB_TESTS=1; temporary users/proposals are cleaned up."""

import os
import hashlib
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import connect_database
from backend.auth import password_hash
from backend.services import query
from pipelines.run_pipeline import run

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="Requires initialized test database"
)


@pytest.fixture
def accounts():
    from backend.auth import attempts, lock

    with lock:
        attempts.clear()  # Each test has independent login quota.
    names = ["test-" + uuid4().hex[:12] for _ in range(2)]
    password = "test-only-long-password"
    ids = []
    with connect_database() as conn:
        for name, role in zip(names, ["engineer", "approver"]):
            ids.append(
                conn.execute(
                    "INSERT INTO users(username,password_hash,role) VALUES (%s,%s,%s) RETURNING id",
                    (name, password_hash.hash(password), role),
                ).fetchone()[0]
            )
    client = TestClient(app)
    tokens = []
    for name in names:
        response = client.post(
            "/auth/token", data={"username": name, "password": password}
        )
        assert response.status_code == 200
        tokens.append({"Authorization": "Bearer " + response.json()["access_token"]})
    yield client, tokens, ids
    with connect_database() as conn:
        conn.execute("DELETE FROM agent_runs WHERE requested_by=ANY(%s)", (ids,))
        conn.execute(
            "DELETE FROM audit_log WHERE actor_id=ANY(%s) OR remediation_id IN (SELECT id FROM remediations WHERE requested_by=ANY(%s))",
            (ids, ids),
        )
        conn.execute(
            "DELETE FROM exceptions WHERE remediation_id IN (SELECT id FROM remediations WHERE requested_by=ANY(%s))",
            (ids,),
        )
        conn.execute("DELETE FROM remediations WHERE requested_by=ANY(%s)", (ids,))
        conn.execute("DELETE FROM users WHERE id=ANY(%s)", (ids,))


def test_auth_and_views(accounts):
    c, t, _ = accounts
    assert c.get("/posture").status_code == 401
    assert c.get("/posture", headers={"Authorization": "Bearer bad"}).status_code == 401
    assert (
        c.post(
            "/auth/token", data={"username": "missing", "password": "wrong"}
        ).status_code
        == 401
    )
    for path in [
        "/auth/me",
        "/filters",
        "/posture?group_by=team",
        "/violations?page_size=5",
        "/quality",
        "/remediations",
        "/exceptions/expiry",
    ]:
        assert c.get(path, headers=t[0]).status_code == 200, path
    assert c.get("/violations?page_size=101", headers=t[0]).status_code == 422
    assert c.get("/exceptions/expiry").status_code == 401
    assert c.get("/exceptions/expiry?within_days=31", headers=t[0]).status_code == 422
    assert c.get("/exceptions/expiry?state=INVALID", headers=t[0]).status_code == 422
    assert (
        c.get(
            "/posture?from_date=2026-12-01&to_date=2026-11-01", headers=t[0]
        ).status_code
        == 422
    )
    posture = c.get("/posture", headers=t[0]).json()
    assert len(posture["trend"]) == 30
    day = c.get("/posture?snapshot_date=2026-11-23&group_by=account", headers=t[0]).json()
    assert day["latest"]["day"] == "2026-11-23"
    assert len(day["trend"]) == 30
    assert sum(group["passed"] for group in day["groups"]) == day["latest"]["passed"]
    assert sum(group["failed"] for group in day["groups"]) == day["latest"]["failed"]
    assert c.get("/posture?snapshot_date=not-a-date", headers=t[0]).status_code == 422
    empty_day = c.get("/posture?snapshot_date=2026-12-23", headers=t[0]).json()
    assert empty_day["latest"] is None and len(empty_day["trend"]) == 30
    missing = c.get("/violations?rule=OWNER_REQUIRED&page_size=1", headers=t[0]).json()["items"][0]
    hint = c.get(f"/violations/{missing['id']}/owner-suggestion", headers=t[0])
    assert hint.status_code == 200
    assert hint.json()["suggested_owner"].startswith("demo-owner-")
    assert hint.json()["requires_confirmation"] is True
    assert c.get(f"/violations/{missing['id']}/owner-suggestion").status_code == 401
    assert c.get("/violations/999999999999/owner-suggestion", headers=t[0]).status_code == 404


def test_role_change_and_deactivation_take_effect_without_new_login(accounts):
    c, tokens, ids = accounts
    v = c.get("/violations?rule=BUCKET_ENCRYPTION&page_size=1", headers=tokens[0]).json()["items"][0]
    draft = c.post(f"/remediations/{v['id']}/draft", headers=tokens[0], json={"kind": "FIX"}).json()
    with connect_database() as conn:
        conn.execute("UPDATE users SET role='engineer' WHERE id=%s", (ids[1],))
        conn.execute("UPDATE users SET active=false WHERE id=%s", (ids[0],))
    assert c.get("/auth/me", headers=tokens[0]).status_code == 401
    assert c.get("/auth/me", headers=tokens[1]).json()["role"] == "engineer"
    assert c.post(f"/remediations/{draft['id']}/approve", headers=tokens[1], json={"reason": "Former approver"}).status_code == 403
    assert c.get(f"/remediations/{draft['id']}", headers=tokens[1]).json()["status"] == "PENDING"


def test_fix_independent_approval_and_history(accounts):
    c, t, _ = accounts
    v = c.get("/violations?rule=BUCKET_ENCRYPTION&page_size=1", headers=t[0]).json()[
        "items"
    ][0]
    r = c.post(
        f"/remediations/{v['id']}/draft",
        headers=t[0],
        json={"kind": "FIX", "note": "Test simulation"},
    )
    assert r.status_code == 201, r.text
    ident = r.json()["id"]
    url = f"/remediations/{ident}/approve"
    assert (
        c.post(url, headers=t[0], json={"reason": "not authorized"}).status_code == 403
    )
    accepted = c.post(url, headers=t[1], json={"reason": "Evidence reviewed"})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "EXECUTED_SIMULATED"
    assert (
        accepted.json()["simulation_result"]["rule_results"]["BUCKET_ENCRYPTION"]
        == "PASS"
    )
    assert c.post(url, headers=t[1], json={"reason": "repeat"}).status_code == 409
    assert c.get(f"/violations/{v['id']}", headers=t[0]).json()["encrypted"] is False
    detail = c.get(f"/remediations/{ident}", headers=t[0]).json()
    assert len(detail["audit"]) == 2


def test_self_approval_rejected_and_reject_reason(accounts):
    c, t, _ = accounts
    v = c.get("/violations?rule=BUCKET_PRIVATE&page_size=1", headers=t[0]).json()["items"][0]
    r = c.post(
        f"/remediations/{v['id']}/draft", headers=t[1], json={"kind": "FIX"}
    ).json()
    assert (
        c.post(
            f"/remediations/{r['id']}/approve", headers=t[1], json={"reason": "self"}
        ).status_code
        == 403
    )
    r = c.post(
        f"/remediations/{v['id']}/draft", headers=t[0], json={"kind": "FIX"}
    ).json()
    url = f"/remediations/{r['id']}/reject"
    assert c.post(url, headers=t[1], json={"reason": " "}).status_code == 422
    assert (
        c.post(url, headers=t[1], json={"reason": "Needs more evidence"}).json()[
            "status"
        ]
        == "REJECTED"
    )


def test_exception_and_validation(accounts):
    c, t, _ = accounts
    v = query(
        """SELECT rr.id FROM rule_results rr JOIN resource_snapshots s ON s.id=rr.resource_snapshot_id
      WHERE rr.rule_code='REGION_ALLOWED' AND rr.status='FAIL' AND s.owner IS NOT NULL LIMIT 1""",
        one=True,
    )
    now = datetime.now(timezone.utc)
    body = {
        "kind": "EXCEPTION",
        "note": "Temporary demo allowance",
        "owner": "fictional owner",
        "controls": "Review daily",
        "valid_from": now.isoformat(),
        "valid_until": (now + timedelta(days=7)).isoformat(),
    }
    r = c.post(f"/remediations/{v['id']}/draft", headers=t[0], json=body)
    assert r.status_code == 201, r.text
    ident = r.json()["id"]
    assert (
        c.post(
            f"/remediations/{ident}/approve",
            headers=t[1],
            json={"reason": "Temporary scope reviewed"},
        ).json()["status"]
        == "GRANTED"
    )
    assert (
        c.get(f"/remediations/{ident}", headers=t[0]).json()["exception"]["active"]
        is True
    )
    tracked = c.get("/exceptions/expiry?within_days=7&state=EXPIRING_SOON", headers=t[0])
    assert tracked.status_code == 200
    assert any(item["remediation_id"] == ident for item in tracked.json()["items"])
    assert tracked.json()["counts"]["EXPIRING_SOON"] >= 1
    assert c.get("/exceptions/expiry?within_days=0", headers=t[0]).status_code == 422
    with connect_database() as conn:
        conn.execute(
            "UPDATE exceptions SET valid_from=%s,valid_until=%s WHERE remediation_id=%s",
            (now - timedelta(days=3), now - timedelta(days=1), ident),
        )
    expired = c.get("/exceptions/expiry?state=EXPIRED", headers=t[1]).json()
    assert any(item["remediation_id"] == ident for item in expired["items"])
    with connect_database() as conn:
        conn.execute(
            "UPDATE exceptions SET valid_from=%s,valid_until=%s WHERE remediation_id=%s",
            (now + timedelta(days=1), now + timedelta(days=2), ident),
        )
    upcoming = c.get("/exceptions/expiry?state=NOT_STARTED", headers=t[0]).json()
    assert any(item["remediation_id"] == ident for item in upcoming["items"])
    body["valid_until"] = (now + timedelta(days=31)).isoformat()
    assert (
        c.post(f"/remediations/{v['id']}/draft", headers=t[0], json=body).status_code
        == 422
    )
    for changes in [
        {"valid_until": now.isoformat()},
        {"valid_until": (now - timedelta(seconds=1)).isoformat()},
        {"valid_until": (now + timedelta(days=1)).replace(tzinfo=None).isoformat()},
        {"valid_until": (now + timedelta(days=1)).isoformat(), "controls": " "},
    ]:
        assert (
            c.post(
                f"/remediations/{v['id']}/draft", headers=t[0], json={**body, **changes}
            ).status_code
            == 422
        )


def test_invalid_simulation_rolls_back_and_expired_token(accounts):
    import jwt
    from backend.auth import secret

    c, t, ids = accounts
    expired = jwt.encode(
        {"sub": str(ids[0]), "iss": "policyguard", "exp": 1},
        secret(),
        algorithm="HS256",
    )
    assert (
        c.get("/auth/me", headers={"Authorization": "Bearer " + expired}).status_code
        == 401
    )
    v = c.get("/violations?rule=ENV_ALLOWED&page_size=1", headers=t[0]).json()["items"][
        0
    ]
    r = c.post(
        f"/remediations/{v['id']}/draft",
        headers=t[0],
        json={"kind": "FIX", "value": "still-invalid"},
    ).json()
    response = c.post(
        f"/remediations/{r['id']}/approve",
        headers=t[1],
        json={"reason": "Test invalid value"},
    )
    assert response.status_code == 422
    detail = c.get(f"/remediations/{r['id']}", headers=t[0]).json()
    assert detail["status"] == "PENDING"
    assert len(detail["audit"]) == 1
    assert c.get("/violations/999999999", headers=t[0]).status_code == 404
    assert c.get("/remediations/999999999", headers=t[0]).status_code == 404


def test_tag_fix_requires_confirmed_value_before_draft(accounts):
    c, tokens, ids = accounts
    v = c.get(
        "/violations?rule=OWNER_REQUIRED&page_size=1", headers=tokens[0]
    ).json()["items"][0]
    response = c.post(
        f"/remediations/{v['id']}/draft",
        headers=tokens[0],
        json={"kind": "FIX", "value": "  "},
    )
    assert response.status_code == 422
    assert "human-confirmed replacement tag value" in response.json()["error"]["message"]
    assert query(
        "SELECT count(*) AS n FROM remediations WHERE requested_by=%s", (ids[0],), one=True
    )["n"] == 0


def test_concurrent_decisions_have_one_winner(accounts):
    from concurrent.futures import ThreadPoolExecutor

    c, t, _ = accounts
    v = c.get("/violations?rule=BUCKET_PRIVATE&page_size=1", headers=t[0]).json()[
        "items"
    ][0]
    r = c.post(
        f"/remediations/{v['id']}/draft", headers=t[0], json={"kind": "FIX"}
    ).json()

    def act(_):
        return c.post(
            f"/remediations/{r['id']}/approve",
            headers=t[1],
            json={"reason": "Concurrent review"},
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(act, range(2))) == [200, 409]
    assert len(c.get(f"/remediations/{r['id']}", headers=t[0]).json()["audit"]) == 2


def test_input_boundaries_and_empty_results(accounts):
    c, t, _ = accounts
    for path in [
        "/violations/999999999999999999999999999",
        "/remediations/999999999999999999999999999",
        "/violations?page=999999999999999999999999999",
        "/quality?page=999999999999999999999999999",
        "/remediations?page=999999999999999999999999999",
        "/violations?page=0",
        "/violations?severity=INVALID",
        "/violations?snapshot_date=not-a-date",
    ]:
        assert c.get(path, headers=t[0]).status_code == 422, path
    result = c.get("/violations?search=no-such-synthetic-resource", headers=t[0]).json()
    assert result["items"] == [] and result["total"] == 0
    assert c.get("/violations?search=%25", headers=t[0]).json()["total"] == 0
    assert c.get("/violations?search=%21", headers=t[0]).json()["total"] == 0
    result = c.get("/posture?account=no-such-account", headers=t[0]).json()
    assert result == {"latest": None, "trend": [], "groups": [], "group_by": "account"}


def test_conflicting_historical_retry_preserves_quality_results(tmp_path):
    day = "2026-11-30"
    before = query(
        "SELECT check_name,passed,detail,checked_at FROM quality_results WHERE snapshot_date=%s ORDER BY check_name",
        (day,),
    )
    assert len(before) == 9 and all(r["passed"] for r in before)
    raw = b"{"
    (tmp_path / f"{day}.json").write_bytes(raw)
    (tmp_path / "manifest.json").write_text(json.dumps({
        "resources_per_day": 3000,
        "snapshots": [{"file": f"{day}.json", "sha256": hashlib.sha256(raw).hexdigest()}],
    }))
    with pytest.raises(ValueError, match="Conflicting historical partition"):
        run(Path(tmp_path))
    after = query(
        "SELECT check_name,passed,detail,checked_at FROM quality_results WHERE snapshot_date=%s ORDER BY check_name",
        (day,),
    )
    assert after == before


def test_new_snapshot_rejects_changed_resource_identity(tmp_path):
    day = "2028-01-01"
    row = json.loads((Path("data/bronze") / "2026-11-30.json").read_text())[0]
    row["snapshot_date"] = day
    row["account"] = "different-demo-account"
    raw = json.dumps([row]).encode()
    (tmp_path / f"{day}.json").write_bytes(raw)
    (tmp_path / "manifest.json").write_text(json.dumps({
        "resources_per_day": 1,
        "snapshots": [{"file": f"{day}.json", "sha256": hashlib.sha256(raw).hexdigest()}],
    }))
    try:
        with pytest.raises(ValueError, match="Quality checks failed"):
            run(Path(tmp_path))
        assert query("SELECT count(*) AS n FROM snapshots WHERE snapshot_date=%s", (day,), one=True)["n"] == 0
        quality = query("SELECT passed FROM quality_results WHERE snapshot_date=%s AND check_name='stable_identity'", (day,), one=True)
        assert quality == {"passed": False}
    finally:
        with connect_database() as conn:
            conn.execute("DELETE FROM quality_results WHERE snapshot_date=%s", (day,))


def test_tag_simulation_has_consistent_copy(accounts):
    c, t, _ = accounts
    v = c.get("/violations?rule=ENV_ALLOWED&page_size=1", headers=t[0]).json()["items"][
        0
    ]
    r = c.post(
        f"/remediations/{v['id']}/draft",
        headers=t[0],
        json={"kind": "FIX", "value": " DEVELOPMENT "},
    ).json()
    response = c.post(
        f"/remediations/{r['id']}/approve",
        headers=t[1],
        json={"reason": "Verify normalized copy"},
    )
    assert response.status_code == 200
    simulation = response.json()["simulation_result"]
    assert simulation["after"]["environment"] == "development"
    assert simulation["after"]["tags"]["environment"] == "development"
    assert simulation["before"]["environment"] == v["environment"]
    assert (
        c.get(f"/violations/{v['id']}", headers=t[0]).json()["environment"]
        == v["environment"]
    )


def test_agent_trace_requires_independent_approval(accounts, monkeypatch):
    from backend import agent

    c, tokens, _ = accounts
    v = c.get(
        "/violations?rule=BUCKET_ENCRYPTION&page_size=1", headers=tokens[0]
    ).json()["items"][0]
    order = iter(agent.TOOLS)
    monkeypatch.setattr(agent, "choose", lambda context, available: next(order))
    response = c.post(
        f"/agent-runs/{v['id']}",
        headers=tokens[0],
        json={"kind": "FIX", "note": "Synthetic agent integration"},
    )
    assert response.status_code == 201, response.text
    run = response.json()
    assert [
        step["tool"] for step in run["trace"] if step["tool"] in agent.TOOLS
    ] == list(agent.TOOLS)
    proposal = c.get(f"/remediations/{run['remediation_id']}", headers=tokens[0]).json()
    assert (
        proposal["status"] == "PENDING"
        and proposal["proposal"]["agent_run_id"] == run["id"]
    )
    assert proposal["audit"][0]["reason"] == "Local agent proposal submitted"
    assert any("encrypted=true" in step for step in proposal["proposal"]["steps"])
    assert (
        c.post(
            f"/remediations/{run['remediation_id']}/approve",
            headers=tokens[0],
            json={"reason": "self"},
        ).status_code
        == 403
    )
    approved = c.post(
        f"/remediations/{run['remediation_id']}/approve",
        headers=tokens[1],
        json={"reason": "Independent review"},
    )
    assert (
        approved.status_code == 200
        and approved.json()["status"] == "EXECUTED_SIMULATED"
    )
    assert (
        c.get(f"/violations/{v['id']}", headers=tokens[0]).json()["encrypted"] is False
    )


def test_agent_bad_tool_persists_failure_without_draft(accounts, monkeypatch):
    from backend import agent

    c, tokens, ids = accounts
    v = c.get(
        "/violations?rule=BUCKET_ENCRYPTION&page_size=1", headers=tokens[0]
    ).json()["items"][0]

    def invalid(context, available):
        raise ValueError("Unknown or out-of-order tool")

    monkeypatch.setattr(agent, "choose", invalid)
    result = c.post(f"/agent-runs/{v['id']}", headers=tokens[0], json={"kind": "FIX"})
    assert result.status_code == 422
    run = query(
        "SELECT * FROM agent_runs WHERE requested_by=%s ORDER BY id DESC LIMIT 1",
        (ids[0],),
        one=True,
    )
    assert run["status"] == "FAILED" and run["remediation_id"] is None
    assert len(run["trace"]) == 7
    assert all(step["tool"] == "selection_error" for step in run["trace"][:6])
    assert run["trace"][-1]["error"] == "Tool limit reached without a cited draft"


def test_agent_recovers_once_from_invalid_selection(accounts, monkeypatch):
    from backend import agent

    c, tokens, _ = accounts
    v = c.get(
        "/violations?rule=BUCKET_ENCRYPTION&page_size=1", headers=tokens[0]
    ).json()["items"][0]
    order = iter([None, *agent.TOOLS])

    def pick(context, available):
        name = next(order)
        if name is None:
            raise ValueError("Unknown or out-of-order tool")
        return name

    monkeypatch.setattr(agent, "choose", pick)
    result = c.post(f"/agent-runs/{v['id']}", headers=tokens[0], json={"kind": "FIX"})
    assert result.status_code == 201, result.text
    trace = result.json()["trace"]
    assert trace[0]["tool"] == "selection_error"
    assert [step["tool"] for step in trace if step["tool"] in agent.TOOLS] == list(
        agent.TOOLS
    )
    assert all("input" in step and "output" in step for step in trace)


def test_agent_exception_stays_pending_until_officer_grants(accounts, monkeypatch):
    from backend import agent

    c, tokens, _ = accounts
    v = query(
        """SELECT rr.id FROM rule_results rr JOIN resource_snapshots s ON s.id=rr.resource_snapshot_id
                WHERE rr.rule_code='REGION_ALLOWED' AND rr.status='FAIL' AND s.owner IS NOT NULL LIMIT 1""",
        one=True,
    )
    order = iter(["get_violation", "search_policy"])
    monkeypatch.setattr(agent, "choose", lambda context, available: next(order))
    now = datetime.now(timezone.utc)
    body = {
        "kind": "EXCEPTION",
        "owner": "fictional owner",
        "controls": "Review daily",
        "note": "Temporary synthetic exception",
        "valid_from": now.isoformat(),
        "valid_until": (now + timedelta(days=7)).isoformat(),
    }
    result = c.post(f"/agent-runs/{v['id']}", headers=tokens[0], json=body)
    assert result.status_code == 201, result.text
    proposal_id = result.json()["remediation_id"]
    assert (
        c.get(f"/remediations/{proposal_id}", headers=tokens[0]).json()["status"]
        == "PENDING"
    )
    assert (
        c.post(
            f"/remediations/{proposal_id}/approve",
            headers=tokens[0],
            json={"reason": "self"},
        ).status_code
        == 403
    )
    approved = c.post(
        f"/remediations/{proposal_id}/approve",
        headers=tokens[1],
        json={"reason": "Reviewed"},
    )
    assert approved.status_code == 200 and approved.json()["status"] == "GRANTED"
    detail = c.get(f"/remediations/{proposal_id}", headers=tokens[0]).json()
    assert detail["exception"]["active"] and len(detail["audit"]) == 2
