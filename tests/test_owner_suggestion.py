from backend import services


def test_owner_suggestion_abstains_on_conflicting_history(monkeypatch):
    monkeypatch.setattr(services, "violation", lambda _: {
        "rule_code": "OWNER_REQUIRED", "owner": None,
        "resource_id": "demo-s3_bucket-00001", "type": "s3_bucket",
        "snapshot_date": "2026-11-30",
    })
    monkeypatch.setattr(services, "query", lambda *args: [{"owner": "demo-owner-002", "matches": 3}])
    hint = services.owner_suggestion(123)
    assert hint["suggested_owner"] is None
    assert "conflict" in hint["basis"]


def test_owner_suggestion_abstains_on_inconsistent_demo_type(monkeypatch):
    monkeypatch.setattr(services, "violation", lambda _: {
        "rule_code": "OWNER_REQUIRED", "owner": None,
        "resource_id": "demo-ebs_volume-00001", "type": "ebs_volume",
        "snapshot_date": "2026-11-30",
    })
    monkeypatch.setattr(services, "query", lambda *args: (_ for _ in ()).throw(AssertionError("No history query expected")))
    hint = services.owner_suggestion(123)
    assert hint["suggested_owner"] is None
    assert "No supported" in hint["basis"]
