"""Verify a running stack through HTTP, including authentication and real Gold data."""

import argparse
import os
from pathlib import Path
import time
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv


def check_stack(base_url):
    if urlsplit(base_url).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(
            "This smoke checker sends demo credentials only to a local stack"
        )
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    with httpx.Client(
        base_url=base_url.rstrip("/") + "/", timeout=10, trust_env=False
    ) as client:
        deadline = time.monotonic() + 60
        while True:
            try:
                health = client.get("health")
                if health.status_code == 200:
                    break
            except httpx.RequestError:
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError("Stack did not become healthy within 60 seconds")
            time.sleep(1)
        assert health.json()["pgvector"] == "enabled", "Vector extension unavailable"
        assert client.get("posture").status_code == 401, "Anonymous access accepted"
        for role, key in [
            ("engineer", "ENGINEER_PASSWORD"),
            ("approver", "APPROVER_PASSWORD"),
        ]:
            password = os.environ.get(key)
            if not password:
                raise ValueError(f"{key} must be configured for stack verification")
            response = client.post(
                "auth/token", data={"username": role, "password": password}
            )
            assert response.status_code == 200, f"{role} login failed"
            assert response.headers.get("cache-control") == "no-store"
            assert response.headers.get("x-content-type-options") == "nosniff"
            headers = {"Authorization": "Bearer " + response.json()["access_token"]}
            assert client.get("auth/me", headers=headers).json()["role"] == role
            if role == "engineer":
                assert (
                    client.post(
                        "remediations/0/approve",
                        headers=headers,
                        json={"reason": "Smoke role check"},
                    ).status_code
                    == 403
                )
                posture = client.get("posture", headers=headers).json()
                assert len(posture["trend"]) == 30, "Expected 30 loaded snapshots"
                latest = posture["latest"]
                assert (
                    latest["passed"] + latest["failed"] + latest["not_applicable"]
                    == 36000
                )
                assert (
                    round(
                        100 * latest["passed"] / (latest["passed"] + latest["failed"]),
                        2,
                    )
                    == latest["score"]
                )
                filters = client.get("filters", headers=headers).json()
                assert len(filters["rules"]) == 12 and len(filters["dates"]) == 30
                rows = client.get(
                    "violations", params={"rule": "BUCKET_ENCRYPTION"}, headers=headers
                ).json()["items"]
                assert rows and all(
                    row["rule_code"] == "BUCKET_ENCRYPTION" for row in rows
                )
                quality = client.get(
                    "quality", params={"passed": "false"}, headers=headers
                ).json()
                assert quality["total"] == 0, "Failed ingestion checks exist"
                assert client.get("quality", headers=headers).json()["total"] == 270
        ui = client.get(base_url.removesuffix("/api").rstrip("/") + "/violations")
        assert ui.status_code == 200 and 'id="root"' in ui.text, (
            "SPA route fallback failed"
        )
        assert ui.headers.get("x-frame-options") == "DENY"
        assert "frame-ancestors 'none'" in ui.headers.get("content-security-policy", "")
        assert "script-src 'self'" in ui.headers.get("content-security-policy", "")
        oversized = client.post("auth/token", content=b"x" * 32769)
        assert oversized.status_code == 413
        assert oversized.json()["error"]["message"] == "Request body exceeds 32 KiB"
    print(
        "Stack passed: readiness, auth/roles, 30-day Gold scores, 12 rules, quality, filters and SPA routing."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/api")
    args = parser.parse_args()
    check_stack(args.base_url)
