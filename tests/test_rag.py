"""Grounding boundaries without requiring model downloads in CI."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.auth import current_user
from backend.schemas import User
from backend import rag


def test_policy_sections_are_distinct_and_citable():
    chunks = list(rag.sections())
    assert len(chunks) == 17
    assert len({(d, s) for d, s, _ in chunks}) == len(chunks)
    assert any(s == "GOV-01" and "encrypted true" in text for _, s, text in chunks)


def test_unsupported_question_never_calls_chat_model():
    class FakeCursor:
        def execute(self, sql, params):
            self.sql = sql
            return self

        def fetchall(self):
            return [
                {
                    "document_id": "governance",
                    "section": "GOV-01",
                    "source_revision": 1,
                    "content": "Buckets need encryption.",
                    "similarity": 0.8,
                }
            ]

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def execute(self, *_):
            return self

        def fetchone(self):
            return (17,)

        def cursor(self, **_):
            return FakeCursor()

    with (
        patch.object(rag, "connect_database", return_value=FakeConnection()),
        patch.object(rag, "embed", return_value=[0.1, 0.2]),
        patch.object(rag, "model_call") as chat,
    ):
        result = rag.answer("What is the vacation leave policy?")
    assert result["supported"] is False and result["citations"] == []
    chat.assert_not_called()


def test_supported_answer_uses_source_words_and_requested_document():
    class Cursor:
        def execute(self, sql, params):
            assert params[2] == params[3] == "governance"
            return self

        def fetchall(self):
            return [
                {
                    "document_id": "governance",
                    "section": "GOV-01",
                    "source_revision": 1,
                    "content": "## GOV-01 - Encryption\n\nEvery bucket must have encrypted true.",
                    "similarity": 0.8,
                }
            ]

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def execute(self, *_):
            return self

        def fetchone(self):
            return (17,)

        def cursor(self, **_):
            return Cursor()

    with (
        patch.object(rag, "connect_database", return_value=Connection()),
        patch.object(rag, "embed", return_value=[0.1, 0.2]),
        patch.object(
            rag,
            "model_call",
            return_value={
                "message": {
                    "content": "GOV-01: It is required for some invented reason."
                }
            },
        ),
    ):
        result = rag.answer("Why must bucket have encryption?", "governance")
    assert result["supported"] is True
    assert result["answer"] == "GOV-01: Every bucket must have encrypted true."
    assert (
        len(result["citations"]) == 1 and result["citations"][0]["section"] == "GOV-01"
    )


def test_chat_requires_auth_and_valid_question():
    client = TestClient(app)
    assert client.post("/chat", json={"question": "Why encryption?"}).status_code == 401
    app.dependency_overrides[current_user] = lambda: User(
        id=1, username="test", role="engineer", active=True
    )
    try:
        assert client.post("/chat", json={"question": "    "}).status_code == 422
        with patch.object(
            rag,
            "answer",
            return_value={
                "answer": "GOV-01 requires encryption.",
                "supported": True,
                "citations": [
                    {
                        "document_id": "governance",
                        "section": "GOV-01",
                        "source_revision": 1,
                        "excerpt": "Every bucket must be encrypted.",
                    }
                ],
            },
        ):
            result = client.post("/chat", json={"question": "Why encryption?"})
        assert (
            result.status_code == 200
            and result.json()["citations"][0]["section"] == "GOV-01"
        )
    finally:
        app.dependency_overrides.clear()

