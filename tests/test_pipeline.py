from copy import deepcopy
from datetime import date
import pytest
from pipelines.run_pipeline import evaluate, normalize, quality_checks, score, RULES, load_rules
import pipelines.run_pipeline as pipeline
import yaml


def example():
    return {
        "resource_id": "test-1",
        "type": "s3_bucket",
        "account": "demo",
        "region": "ap-south-1",
        "snapshot_date": "2026-11-30",
        "created_at": "2026-01-01",
        "last_used": "2026-11-01",
        "encrypted": True,
        "public_access": False,
        "tags": {
            "owner": "owner",
            "team": "team",
            "environment": "production",
            "cost_center": "cc",
            "project": "project",
            "data_classification": "internal",
        },
    }


@pytest.mark.parametrize("code", [r[0] for r in RULES])
@pytest.mark.parametrize("outcome", ["PASS", "FAIL"])
def test_each_rule_positive_negative(code, outcome):
    row = example()
    if code == "VOLUME_ENCRYPTION":
        row["type"] = "ebs_volume"
    if code == "IDLE_LIMIT":
        row["type"] = "ec2_instance"
        row["encrypted"] = None
    if outcome == "PASS":
        assert evaluate(row)[code] == outcome
        return
    bad = deepcopy(row)
    fields = {
        "OWNER_REQUIRED": "owner",
        "TEAM_REQUIRED": "team",
        "ENV_REQUIRED": "environment",
        "COST_CENTER_REQUIRED": "cost_center",
        "PROJECT_REQUIRED": "project",
    }
    if code in fields:
        bad["tags"].pop(fields[code])
    elif code == "ENV_ALLOWED":
        bad["tags"]["environment"] = "sandbox"
    elif code == "PROD_CLASSIFICATION":
        bad["tags"]["data_classification"] = "unknown"
    elif code in ("BUCKET_ENCRYPTION", "VOLUME_ENCRYPTION"):
        bad["encrypted"] = False
    elif code == "BUCKET_PRIVATE":
        bad["public_access"] = True
    elif code == "REGION_ALLOWED":
        bad["region"] = "us-east-1"
    else:
        bad["last_used"] = "2026-10-30"
    assert evaluate(bad)[code] == "FAIL"


def test_applicability_and_idle_boundary():
    r = example()
    r["type"] = "ec2_instance"
    r["encrypted"] = None
    r["last_used"] = "2026-10-31"
    result = evaluate(r)
    assert result["IDLE_LIMIT"] == "PASS"
    assert result["BUCKET_ENCRYPTION"] == "NOT_APPLICABLE"
    assert result["BUCKET_PRIVATE"] == "NOT_APPLICABLE"
    r["tags"].pop("environment")
    assert evaluate(r)["ENV_ALLOWED"] == "NOT_APPLICABLE"
    assert evaluate(r)["PROD_CLASSIFICATION"] == "NOT_APPLICABLE"


def test_normalize_and_score():
    r = example()
    r["tags"]["owner"] = "  "
    r["tags"]["environment"] = " Production "
    n = normalize(r)
    assert n["tags"]["owner"] is None
    assert n["tags"]["environment"] == "production"
    assert r["tags"]["owner"] == "  "
    assert score(9, 2) == 81.82
    assert score(0, 0) is None


def test_quality_recognized_but_disallowed_region():
    r = example()
    r["region"] = "us-east-1"
    assert all(quality_checks([r], date(2026, 11, 30), 1).values())
    assert evaluate(r)["REGION_ALLOWED"] == "FAIL"
    r["region"] = "invalid"
    assert not quality_checks([r], date(2026, 11, 30), 1)["recognized_region_type"]


def test_quality_duplicate_and_invalid_types():
    r = example()
    assert not quality_checks([r, r], date(2026, 11, 30), 2)["unique_identity"]
    r["public_access"] = "false"
    assert not quality_checks([r], date(2026, 11, 30), 1)["schema_and_dates"]


def test_yaml_rules_drive_evaluation_without_executable_expressions(tmp_path, monkeypatch):
    definitions = load_rules()
    edited = deepcopy(definitions)
    edited[-1]["days"] = 15
    path = tmp_path / "rules.yaml"
    path.write_text(yaml.safe_dump({"version": 1, "rules": edited}))
    monkeypatch.setattr(pipeline, "DEFINITIONS", load_rules(path))
    row = example()
    row["type"] = "ec2_instance"
    assert pipeline.evaluate(row)["IDLE_LIMIT"] == "FAIL"
    edited[-1]["check"] = "python_eval"
    path.write_text(yaml.safe_dump({"version": 1, "rules": edited}))
    with pytest.raises(ValueError, match="Unsupported"):
        load_rules(path)
    edited[-1]["check"] = "idle_within_days"
    edited[-1]["days"] = -1
    path.write_text(yaml.safe_dump({"version": 1, "rules": edited}))
    with pytest.raises(ValueError, match="idle limit"):
        load_rules(path)
    edited[-1]["days"] = 30
    edited[-1]["check"] = ["not", "an", "operator"]
    path.write_text(yaml.safe_dump({"version": 1, "rules": edited}))
    with pytest.raises(ValueError, match="Unsupported"):
        load_rules(path)
