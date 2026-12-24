"""Agent tool and optional reviewer boundaries without network access."""

import pytest
from fastapi import HTTPException

from backend import agent
from backend.schemas import AgentRequest


def test_model_tool_is_allowlisted(monkeypatch):
    monkeypatch.setattr(
        agent.rag,
        "model_call",
        lambda *_: {"message": {"content": '{"tool":"approve"}'}},
    )
    with pytest.raises(ValueError, match="out-of-order"):
        agent.choose({}, ["get_violation"])
    monkeypatch.setattr(
        agent.rag,
        "model_call",
        lambda *_: {"message": {"content": '{"tool":"get_violation", "sql":"DROP"}'}},
    )
    with pytest.raises(ValueError, match="out-of-order"):
        agent.choose({}, ["get_violation"])


def test_dual_review_requires_key(monkeypatch):
    monkeypatch.setenv("AGENT_REVIEW_MODE", "dual")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        agent.review_candidate(
            {"rule_code": "BUCKET_ENCRYPTION"}, [], AgentRequest(kind="FIX")
        )


def test_concurrent_agent_slot_rejects(monkeypatch):
    agent.SLOT.acquire()
    try:
        with pytest.raises(HTTPException) as exc:
            agent.run(1, AgentRequest(kind="FIX"), None)
        assert exc.value.status_code == 429
    finally:
        agent.SLOT.release()

