"""Read models and transactional human decisions, separate from HTTP routing."""

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import re

from fastapi import HTTPException
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.database import connect_database
from pipelines.run_pipeline import evaluate, normalize, score


def query(sql, params=(), one=False, conn=None):
    if conn is None:
        with connect_database() as db:
            return query(sql, params, one, db)
    cur = conn.cursor(row_factory=dict_row).execute(sql, params)
    return cur.fetchone() if one else cur.fetchall()


def latest():
    return query("SELECT max(snapshot_date) AS day FROM snapshots", one=True)["day"]


def filters(values, mapping):
    parts = []
    params = []
    for key, column in mapping.items():
        if values.get(key) is not None and values[key] != "":
            parts.append(f"{column}=%s")
            params.append(values[key])
    return parts, params


def posture(
    account=None, team=None, rule=None, from_date=None, to_date=None, group_by="account", snapshot_date=None
):
    parts, params = filters(
        locals(), {"account": "d.account", "team": "d.team", "rule": "d.rule_code"}
    )
    if from_date:
        parts.append("s.snapshot_date>=%s")
        params.append(from_date)
    if to_date:
        parts.append("s.snapshot_date<=%s")
        params.append(to_date)
    where = " AND ".join(parts) or "TRUE"
    rows = query(
        f"""SELECT s.snapshot_date AS day,sum(pass_count)::bigint AS passed,sum(fail_count)::bigint AS failed,
        sum(na_count)::bigint AS not_applicable FROM daily_compliance d JOIN snapshots s ON s.id=d.snapshot_id
        WHERE {where} GROUP BY s.snapshot_date ORDER BY day""",
        params,
    )
    for r in rows:
        r["score"] = score(r["passed"], r["failed"])
    column = {"account": "d.account", "team": "d.team", "rule": "d.rule_code"}[group_by]
    selected = next((row for row in rows if row["day"] == snapshot_date), None) if snapshot_date else (rows[-1] if rows else None)
    end = selected["day"] if selected else None
    groups = []
    if end:
        groups = query(
            f"""SELECT {column} AS name,sum(pass_count)::bigint AS passed,sum(fail_count)::bigint AS failed
            FROM daily_compliance d JOIN snapshots s ON s.id=d.snapshot_id WHERE {where} AND s.snapshot_date=%s GROUP BY {column} ORDER BY name""",
            [*params, end],
        )
        for r in groups:
            r["score"] = score(r["passed"], r["failed"])
    return {
        "latest": selected,
        "trend": rows,
        "groups": groups,
        "group_by": group_by,
    }


JOIN = """FROM rule_results rr JOIN rules p ON p.code=rr.rule_code
 JOIN resource_snapshots rs ON rs.id=rr.resource_snapshot_id JOIN resources r USING(resource_id)
 JOIN snapshots s ON s.id=rs.snapshot_id"""
SELECT = """rr.id,rr.rule_code,p.title,p.severity,p.section,rr.status,r.resource_id,r.type,r.account,r.region,
 s.snapshot_date,rs.owner,rs.team,rs.environment,rs.cost_center,rs.project,rs.data_classification,
 rs.encrypted,rs.public_access,rs.last_used,rs.tags"""


def violations(values, page, page_size):
    values = dict(values)
    values["snapshot_date"] = values.get("snapshot_date") or latest()
    parts, params = filters(
        values,
        {
            "snapshot_date": "s.snapshot_date",
            "account": "r.account",
            "team": "rs.team",
            "rule": "rr.rule_code",
            "type": "r.type",
            "region": "r.region",
            "severity": "p.severity",
        },
    )
    parts.append("rr.status='FAIL'")
    if values.get("search"):
        # The input is a literal resource-ID fragment, not a SQL LIKE pattern.
        parts.append("r.resource_id ILIKE %s ESCAPE '!'")
        term = values["search"].replace("!", "!!").replace("%", "!%").replace("_", "!_")
        params.append("%" + term + "%")
    where = " AND ".join(parts)
    total = query(f"SELECT count(*) AS n {JOIN} WHERE {where}", params, True)["n"]
    items = query(
        f"SELECT {SELECT} {JOIN} WHERE {where} ORDER BY rr.id LIMIT %s OFFSET %s",
        [*params, page_size, (page - 1) * page_size],
    )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def violation(ident, conn=None):
    row = query(
        f"SELECT {SELECT} {JOIN} WHERE rr.id=%s AND rr.status='FAIL'",
        (ident,),
        True,
        conn,
    )
    if row is None:
        raise HTTPException(404, "Violation not found")
    return row


def owner_suggestion(ident):
    v = violation(ident)
    if v["rule_code"] != "OWNER_REQUIRED" or v["owner"]:
        return {"suggested_owner": None, "basis": "This is not a missing-owner violation.", "historical_matches": 0}
    match = re.fullmatch(r"demo-(s3_bucket|ebs_volume|ec2_instance)-(\d{5})", v["resource_id"])
    if (
        not match
        or match.group(1) != v["type"]
        or not 1 <= int(match.group(2)) <= 3000
        or ("s3_bucket", "ebs_volume", "ec2_instance")[(int(match.group(2)) - 1) % 3] != v["type"]
    ):
        return {"suggested_owner": None, "basis": "No supported demo naming convention.", "historical_matches": 0}
    candidate = f"demo-owner-{(int(match.group(2)) - 1) % 60 + 1:03d}"
    history = query(
        """SELECT rs.owner, count(*)::integer AS matches FROM resource_snapshots rs
        JOIN snapshots s ON s.id=rs.snapshot_id WHERE rs.resource_id=%s
        AND s.snapshot_date<=%s AND rs.owner IS NOT NULL
        GROUP BY rs.owner ORDER BY matches DESC""",
        (v["resource_id"], v["snapshot_date"]),
    )
    if history and (len(history) != 1 or history[0]["owner"] != candidate):
        return {"suggested_owner": None, "basis": "Prior owner tags conflict with the naming convention; investigate manually.", "historical_matches": 0}
    matches = history[0]["matches"] if history else 0
    basis = f"Demo resource number suggests {candidate}; {matches} earlier matching snapshot(s). Confirm with a person before using it."
    return {"suggested_owner": candidate, "basis": basis, "historical_matches": matches}


def exception_expiry(within_days, state, page, page_size):
    source = """WITH tracked AS (
      SELECT e.id,e.remediation_id,r.resource_id,rr.rule_code,
      m.proposal->>'owner' AS owner,e.valid_from,e.valid_until,
      CASE WHEN now()<e.valid_from THEN 'NOT_STARTED'
           WHEN now()>=e.valid_until THEN 'EXPIRED'
           WHEN e.valid_until<=now()+(%s * interval '1 day') THEN 'EXPIRING_SOON'
           ELSE 'ACTIVE' END AS state
      FROM exceptions e JOIN remediations m ON m.id=e.remediation_id
      JOIN rule_results rr ON rr.id=m.violation_id
      JOIN resource_snapshots rs ON rs.id=rr.resource_snapshot_id
      JOIN resources r ON r.resource_id=rs.resource_id
      WHERE m.status='GRANTED'
    )"""
    counts = {key: 0 for key in ("NOT_STARTED", "ACTIVE", "EXPIRING_SOON", "EXPIRED")}
    for row in query(source + " SELECT state,count(*)::integer AS n FROM tracked GROUP BY state", (within_days,)):
        counts[row["state"]] = row["n"]
    where = "WHERE state=%s" if state else ""
    params = [within_days, *([state] if state else [])]
    total = query(source + f" SELECT count(*)::integer AS n FROM tracked {where}", params, True)["n"]
    items = query(source + f" SELECT * FROM tracked {where} ORDER BY valid_until,id LIMIT %s OFFSET %s",
                  [*params, page_size, (page-1)*page_size])
    return {"items": items, "total": total, "page": page, "page_size": page_size, "counts": counts}


def record_row(v):
    return {
        **v,
        "snapshot_date": str(v["snapshot_date"]),
        "last_used": str(v["last_used"]),
        "tags": {
            k: v[k]
            for k in (
                "owner",
                "team",
                "environment",
                "cost_center",
                "project",
                "data_classification",
            )
            if v[k] is not None
        },
    }


def citation(section):
    document = {"TAG": "tagging", "GOV": "governance", "EXC": "exceptions"}[section[:3]]
    text = (
        Path(__file__).resolve().parents[1] / "docs" / "policies" / f"{document}.md"
    ).read_text(encoding="utf-8")
    chunk = next((s for s in text.split("\n## ") if s.startswith(section)), None)
    if not chunk:
        raise HTTPException(503, "Policy section unavailable")
    return {
        "document_id": document,
        "section": section,
        "source_revision": 1,
        "excerpt": chunk.strip(),
    }


def evidence(v, kind):
    sections = [v["section"]]
    if kind == "EXCEPTION":
        sections += ["EXC-01", "EXC-03", "EXC-04"]
        if v["rule_code"] == "BUCKET_PRIVATE":
            sections.append("EXC-02")
    return [citation(section) for section in sections]


def proposed_steps(v, body):
    if body.kind == "EXCEPTION":
        return [
            "Confirm the named owner, scope, reason and compensating controls",
            "Check the exception end is within 30 days and policy conditions hold",
            "Request an independent officer decision; retain the technical failure",
        ]
    code = v["rule_code"]
    if code in ("REGION_ALLOWED", "IDLE_LIMIT"):
        action = (
            "review a region migration"
            if code == "REGION_ALLOWED"
            else "review idle usage with the owner"
        )
        return [
            "Confirm the synthetic resource and responsible owner",
            action,
            "Request an independent officer decision; make no real cloud change",
        ]
    if code in ("BUCKET_ENCRYPTION", "VOLUME_ENCRYPTION"):
        action = "set encrypted=true"
    elif code == "BUCKET_PRIVATE":
        action = "set public_access=false"
    else:
        action = f"set { {'OWNER_REQUIRED': 'owner', 'TEAM_REQUIRED': 'team', 'ENV_REQUIRED': 'environment', 'ENV_ALLOWED': 'environment', 'COST_CENTER_REQUIRED': 'cost_center', 'PROJECT_REQUIRED': 'project', 'PROD_CLASSIFICATION': 'data_classification'}[code] } to the human-confirmed value"
    return [
        "Confirm the synthetic resource and its policy failure",
        f"In a simulated copy, {action}",
        "Re-evaluate the relevant rule and request an independent officer decision",
    ]


def make_draft(ident, body, user, run_id=None):
    v = violation(ident)
    if body.kind == "FIX" and v["rule_code"] in {
        "OWNER_REQUIRED", "TEAM_REQUIRED", "ENV_REQUIRED", "ENV_ALLOWED",
        "COST_CENTER_REQUIRED", "PROJECT_REQUIRED", "PROD_CLASSIFICATION",
    } and not (body.value or "").strip():
        raise HTTPException(422, "A human-confirmed replacement tag value is required")
    if body.kind == "EXCEPTION":
        if v["rule_code"] == "OWNER_REQUIRED" or not v["owner"]:
            raise HTTPException(
                422, "Establish resource owner before requesting an exception"
            )
        if v["rule_code"] == "BUCKET_PRIVATE" and v["data_classification"] != "public":
            raise HTTPException(
                422, "Public bucket exception requires public classification"
            )
        if body.valid_until <= datetime.now(timezone.utc):
            raise HTTPException(422, "Exception end must be in the future")
    proposal = body.model_dump(mode="json")
    proposal["source"] = "bounded_ollama_agent" if run_id else "manual_policy_template"
    if run_id:
        proposal["agent_run_id"] = run_id
        proposal["steps"] = proposed_steps(v, body)
    proposal["summary"] = f"Review {v['title']} for {v['resource_id']}"
    proposal["simulation_only"] = True
    citations = evidence(v, body.kind)
    with connect_database() as conn:
        row = query(
            """INSERT INTO remediations(violation_id,requested_by,kind,proposal,citations)
          VALUES (%s,%s,%s,%s,%s) RETURNING *""",
            (ident, user.id, body.kind, Jsonb(proposal), Jsonb(citations)),
            True,
            conn,
        )
        conn.execute(
            "INSERT INTO audit_log(remediation_id,actor_id,action,reason) VALUES (%s,%s,%s,%s)",
            (
                row["id"], user.id, "PENDING",
                "Local agent proposal submitted" if run_id else "Manual policy-based proposal submitted",
            ),
        )
    return row


def simulate(v, proposal):
    before = record_row(v)
    after = deepcopy(before)
    code = v["rule_code"]
    if code in ("BUCKET_ENCRYPTION", "VOLUME_ENCRYPTION"):
        after["encrypted"] = True
    elif code == "BUCKET_PRIVATE":
        after["public_access"] = False
    elif code in ("REGION_ALLOWED", "IDLE_LIMIT"):
        return {
            "mode": "plan_only",
            "message": "Human-reviewed action plan; no migration, deletion or score improvement asserted.",
        }
    else:
        field = {
            "OWNER_REQUIRED": "owner",
            "TEAM_REQUIRED": "team",
            "ENV_REQUIRED": "environment",
            "ENV_ALLOWED": "environment",
            "COST_CENTER_REQUIRED": "cost_center",
            "PROJECT_REQUIRED": "project",
            "PROD_CLASSIFICATION": "data_classification",
        }[code]
        value = (proposal.get("value") or "").strip()
        if not value:
            raise HTTPException(
                422, "A human-confirmed replacement tag value is required"
            )
        after["tags"][field] = value
        after = normalize(after)
        # Keep the flattened evidence and normalized tags in agreement.
        after[field] = after["tags"][field]
    results = evaluate(after)
    if results[code] != "PASS":
        raise HTTPException(422, "Proposed value does not satisfy the rule")
    old = evaluate(before)
    return {
        "mode": "simulated_copy",
        "before": before,
        "after": after,
        "rule_results": results,
        "before_score": score(
            list(old.values()).count("PASS"), list(old.values()).count("FAIL")
        ),
        "projected_score": score(
            list(results.values()).count("PASS"), list(results.values()).count("FAIL")
        ),
    }


def decide(ident, body, user, approve):
    with connect_database() as conn:
        r = query(
            "SELECT * FROM remediations WHERE id=%s FOR UPDATE", (ident,), True, conn
        )
        if not r:
            raise HTTPException(404, "Proposal not found")
        if user.role != "approver" or r["requested_by"] == user.id:
            raise HTTPException(403, "An independent approver must decide")
        if r["status"] != "PENDING":
            raise HTTPException(409, "Proposal already decided")
        if not body.reason.strip():
            raise HTTPException(422, "Decision reason required")
        status = "REJECTED"
        result = None
        if approve:
            v = violation(r["violation_id"], conn)
            if r["citations"] != evidence(v, r["kind"]):
                raise HTTPException(
                    409, "Policy evidence changed; submit a new proposal"
                )
            if r["kind"] == "FIX":
                result = simulate(v, r["proposal"])
                status = "EXECUTED_SIMULATED"
            else:
                from backend.schemas import Draft

                # Stored proposals also contain server-owned evidence metadata.
                # Validate only request fields here; the HTTP schema stays strict.
                proposal = Draft.model_validate({
                    key: value for key, value in r["proposal"].items()
                    if key in Draft.model_fields
                })
                if (
                    not v["owner"]
                    or v["rule_code"] == "OWNER_REQUIRED"
                    or (
                        v["rule_code"] == "BUCKET_PRIVATE"
                        and v["data_classification"] != "public"
                    )
                    or proposal.valid_until <= datetime.now(timezone.utc)
                ):
                    raise HTTPException(422, "Exception is no longer eligible")
                conn.execute(
                    "INSERT INTO exceptions(remediation_id,valid_from,valid_until,rationale) VALUES (%s,%s,%s,%s)",
                    (ident, proposal.valid_from, proposal.valid_until, proposal.note),
                )
                status = "GRANTED"
        conn.execute(
            "UPDATE remediations SET status=%s,decided_by=%s,decided_at=now(),reason=%s,simulation_result=%s WHERE id=%s",
            (status, user.id, body.reason, Jsonb(result) if result else None, ident),
        )
        conn.execute(
            "INSERT INTO audit_log(remediation_id,actor_id,action,reason) VALUES (%s,%s,%s,%s)",
            (ident, user.id, status, body.reason),
        )
        return query("SELECT * FROM remediations WHERE id=%s", (ident,), True, conn)

