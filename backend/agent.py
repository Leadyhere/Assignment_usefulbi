"""Bounded local model tool loop; all effects are pending human-reviewed drafts."""

import json
import os
from threading import BoundedSemaphore
from time import monotonic

import httpx
from fastapi import HTTPException
from psycopg.types.json import Jsonb

from backend import rag, services
from backend.database import connect_database

SLOT = BoundedSemaphore(1)
TOOLS = ("get_violation", "get_resource", "search_policy", "draft_remediation")


def review_candidate(violation, evidence, body):
    mode = os.getenv("AGENT_REVIEW_MODE", "local")
    if mode == "local":
        return {"mode": "local", "reviewed": False}
    if mode != "dual":
        raise ValueError("Unknown agent review mode")
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise ValueError("Dual review requires GROQ_API_KEY")
    # Only synthetic scope and cited policy excerpts leave the laptop in dual mode.
    payload = {
        "model": os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": 'Review a fictional policy proposal. Reply JSON {"agree":true|false,"section":"ID"}. Never approve an action.',
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "rule": violation["rule_code"],
                        "kind": body.kind,
                        "candidate": {
                            "value": body.value,
                            "reason": body.note,
                            "controls": body.controls,
                            "valid_until": body.valid_until.isoformat()
                            if body.valid_until
                            else None,
                        },
                        "policy": [
                            {"section": c["section"], "excerpt": c["excerpt"][:750]}
                            for c in evidence
                        ],
                    }
                ),
            },
        ],
    }
    try:
        with httpx.Client(timeout=20, trust_env=False) as client:
            response = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + key},
                json=payload,
            )
            response.raise_for_status()
            output = json.loads(response.json()["choices"][0]["message"]["content"])
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
        raise ValueError("Hosted review unavailable or invalid") from exc
    if output.get("agree") is not True or output.get("section") not in {
        c["section"] for c in evidence
    }:
        raise ValueError("Hosted reviewer did not confirm cited policy")
    return {"mode": "dual", "reviewed": True, "section": output["section"]}


def choose(context, available):
    result = rag.model_call(
        "/api/chat",
        {
            "model": os.getenv("CHAT_MODEL", "qwen3:1.7b"),
            "stream": False,
            "think": False,
            "format": "json",
            "options": {"temperature": 0, "num_predict": 120},
            "messages": [
                {
                    "role": "system",
                    "content": 'Select exactly one next tool from the allowed list. Return only JSON: {"tool":"name"}. Never add arguments. The server supplies scoped inputs. Do not approve or execute.',
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {"available": available, "completed": context}
                    ),
                },
            ],
        },
    )
    try:
        selection = json.loads(result["message"]["content"])
        name = selection["tool"]
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Model returned invalid tool selection") from exc
    if (
        not isinstance(selection, dict)
        or set(selection) != {"tool"}
        or name not in available
    ):
        raise ValueError("Unknown or out-of-order tool")
    return name


def run(ident, body, user):
    if not SLOT.acquire(blocking=False):
        raise HTTPException(429, "One local agent run at a time; retry shortly")
    try:
        return _run(ident, body, user)
    finally:
        SLOT.release()


def _run(ident, body, user):
    violation = services.violation(ident)
    with connect_database() as conn:
        run_id = conn.execute(
            "INSERT INTO agent_runs(violation_id,requested_by,status) VALUES (%s,%s,'RUNNING') RETURNING id",
            (ident, user.id),
        ).fetchone()[0]
    trace = []
    evidence = []
    draft = None
    started = monotonic()
    try:
        for step in range(6):
            if monotonic() - started > 170:
                raise ValueError("Agent time budget exceeded")
            available = [
                tool for tool in TOOLS if tool not in [item["tool"] for item in trace]
            ]
            if not {"get_violation", "get_resource", "search_policy"}.issubset(
                {item["tool"] for item in trace}
            ):
                available.remove("draft_remediation")
            if not available:
                break
            try:
                name = (
                    available[0]
                    if len(available) == 1
                    else choose(
                        {
                            "rule": violation["rule_code"],
                            "resource": violation["resource_id"],
                            "steps": [
                                {"tool": item["tool"], "output": item["output"]}
                                for item in trace
                                if item["tool"] in TOOLS
                            ],
                        },
                        available,
                    )
                )
            except ValueError as exc:
                trace.append(
                    {
                        "step": step + 1,
                        "tool": "selection_error",
                        "input": {"available": available},
                        "output": {"error": str(exc)},
                    }
                )
                continue
            if name == "get_violation":
                output = {
                    "id": ident,
                    "rule": violation["rule_code"],
                    "status": violation["status"],
                }
            elif name == "get_resource":
                output = {
                    "resource_id": violation["resource_id"],
                    "type": violation["type"],
                    "owner": violation["owner"],
                    "tags": violation["tags"],
                    "encrypted": violation["encrypted"],
                    "public_access": violation["public_access"],
                }
            elif name == "search_policy":
                evidence = services.evidence(violation, body.kind)
                output = {
                    "sections": [c["section"] for c in evidence],
                    "excerpts": [c["excerpt"][:750] for c in evidence],
                }
            else:
                if not evidence or not {"get_violation", "get_resource"}.issubset(
                    {item["tool"] for item in trace}
                ):
                    raise ValueError("Evidence tools must run before a draft")
                review = review_candidate(violation, evidence, body)
                trace.append(
                    {
                        "step": step + 1,
                        "tool": "review_candidate",
                        "input": {"rule": violation["rule_code"], "kind": body.kind},
                        "output": review,
                    }
                )
                # Draft values and exception scope must come from the human request.
                if body.kind == "FIX":
                    services.simulate(violation, body.model_dump())
                draft = services.make_draft(ident, body, user, run_id)
                output = {
                    "remediation_id": draft["id"],
                    "status": "PENDING",
                    "simulation_only": True,
                }
            scoped_input = {
                "get_violation": {"violation_id": ident},
                "get_resource": {"resource_id": violation["resource_id"]},
                "search_policy": {"section": violation["section"]},
                "draft_remediation": {
                    "kind": body.kind,
                    "violation_id": ident,
                    "confirmed_value": body.value,
                },
            }[name]
            trace.append(
                {
                    "step": step + 1,
                    "tool": name,
                    "input": scoped_input,
                    "output": output,
                }
            )
            if draft:
                break
        if not draft:
            raise ValueError("Tool limit reached without a cited draft")
        status = "PENDING_REVIEW"
        recommendation = {
            "remediation_id": draft["id"],
            "kind": body.kind,
            "citations": [c["section"] for c in evidence],
        }
    except (ValueError, HTTPException) as exc:
        status = "FAILED"
        recommendation = {
            "error": str(exc.detail) if isinstance(exc, HTTPException) else str(exc)
        }
        trace.append({"step": len(trace) + 1, "error": recommendation["error"]})
    with connect_database() as conn:
        conn.execute(
            "UPDATE agent_runs SET status=%s,trace=%s,recommendation=%s,remediation_id=%s,finished_at=now() WHERE id=%s",
            (
                status,
                Jsonb(trace),
                Jsonb(recommendation),
                draft["id"] if draft else None,
                run_id,
            ),
        )
    if status == "FAILED":
        raise HTTPException(
            422, f"Agent run #{run_id} failed: {recommendation['error']}"
        )
    return get_run(run_id)


def get_run(ident):
    row = services.query("SELECT * FROM agent_runs WHERE id=%s", (ident,), one=True)
    if not row:
        raise HTTPException(404, "Agent run not found")
    return row
