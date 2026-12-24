"""Ten real local agent runs for assignment AC-03; creates labelled synthetic pending drafts."""

import json
from time import monotonic
from pathlib import Path

from fastapi import HTTPException

from backend.agent import run
from backend.schemas import AgentRequest, User
from backend.services import query, evidence, violation

CASES = [
    ("BUCKET_ENCRYPTION", None),
    ("VOLUME_ENCRYPTION", None),
    ("BUCKET_PRIVATE", None),
    ("REGION_ALLOWED", None),
    ("IDLE_LIMIT", None),
    ("OWNER_REQUIRED", "demo-owner"),
    ("TEAM_REQUIRED", "demo-team"),
    ("ENV_REQUIRED", "development"),
    ("ENV_ALLOWED", "development"),
    ("COST_CENTER_REQUIRED", "CC-100"),
]


def sample():
    u = query(
        "SELECT id,username,role,active FROM users WHERE username='engineer'", one=True
    )
    if not u:
        raise RuntimeError("Seed engineer user first")
    results = []
    for code, value in CASES:
        v = query(
            "SELECT id FROM rule_results WHERE rule_code=%s AND status='FAIL' ORDER BY id DESC LIMIT 1",
            (code,),
            one=True,
        )
        if not v:
            raise RuntimeError(f"Missing synthetic violation for {code}")
        started = monotonic()
        try:
            agent_run = run(
                v["id"],
                AgentRequest(
                    kind="FIX", value=value, note="AC-03 synthetic citation sample"
                ),
                User(**u),
            )
            proposal = query(
                "SELECT * FROM remediations WHERE id=%s",
                (agent_run["remediation_id"],),
                one=True,
            )
            expected = evidence(violation(v["id"]), "FIX")
            valid = bool(proposal["citations"]) and proposal["citations"] == expected
            item = {
                "rule": code,
                "run_id": agent_run["id"],
                "proposal_id": proposal["id"],
                "status": proposal["status"],
                "citation_valid": valid,
                "sections": [c["section"] for c in proposal["citations"]],
                "tools": [t.get("tool") for t in agent_run["trace"] if t.get("tool")],
                "seconds": round(monotonic() - started, 2),
            }
        except HTTPException as exc:
            item = {
                "rule": code,
                "error": str(exc.detail),
                "citation_valid": False,
                "seconds": round(monotonic() - started, 2),
            }
        results.append(item)
        print(
            f"{len(results)}/10 {code}: {'valid' if item['citation_valid'] else 'FAILED'}",
            flush=True,
        )
        Path("docs/agent_sample.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8"
        )
    return results


if __name__ == "__main__":
    rows = sample()
    print(f"Valid citations: {sum(r['citation_valid'] for r in rows)}/{len(rows)}")
