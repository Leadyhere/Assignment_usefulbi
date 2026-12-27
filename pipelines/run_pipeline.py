"""Deterministic Bronze -> typed Silver -> Gold; no model or cloud calls."""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import yaml

from psycopg.types.json import Jsonb
from backend.database import connect_database
from pipelines.generate_synthetic import validate_snapshot, TYPES, REGIONS, TAG_NAMES

RULE_FILE = Path(__file__).with_name("rules.yaml")
# The first YAML edition matches the former hardcoded checks. Fingerprint the
# parsed definitions, so Windows line endings and harmless formatting do not
# change the identity of the rule set.
LEGACY_RULESET_SHA256 = "40464b7aafb73c768df65cd6f57a9a3823e8d830bc6aada1b9feebd6c8cb954a"
EARLY_FILE_SHA256 = "dc8ccb608932221fc7b31bffd75b56dd70a1ed3c6fbf79b9e21a6fa51e6a2b4a"
EXPECTED_CODES = (
    "OWNER_REQUIRED", "TEAM_REQUIRED", "ENV_REQUIRED", "ENV_ALLOWED",
    "COST_CENTER_REQUIRED", "PROJECT_REQUIRED", "PROD_CLASSIFICATION",
    "BUCKET_ENCRYPTION", "VOLUME_ENCRYPTION", "BUCKET_PRIVATE",
    "REGION_ALLOWED", "IDLE_LIMIT",
)
CHECK_KEYS = {
    "tag_present": {"field"},
    "tag_allowed": {"field", "allowed", "skip_missing", "environment"},
    "field_equals": {"field", "expected", "types"},
    "field_allowed": {"field", "allowed"},
    "idle_within_days": {"days", "types"},
}
COMMON_KEYS = {"code", "title", "severity", "section", "check"}


def load_rules(path=RULE_FILE):
    """Read a limited declarative grammar; YAML cannot execute arbitrary code."""
    try:
        document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError("Rule YAML could not be read") from exc
    if not isinstance(document, dict) or set(document) != {"version", "rules"} or document["version"] != 1 or type(document["version"]) is not int:
        raise ValueError("Rule YAML must contain version 1 and rules")
    rules = document["rules"]
    if not isinstance(rules, list) or [r.get("code") if isinstance(r, dict) else None for r in rules] != list(EXPECTED_CODES):
        raise ValueError("Rule YAML must define each supported code once, in order")
    for r in rules:
        check = r.get("check")
        if not isinstance(check, str) or check not in CHECK_KEYS or not COMMON_KEYS <= set(r) or set(r) - COMMON_KEYS - CHECK_KEYS[check]:
            raise ValueError(f"Unsupported rule definition: {r.get('code')}")
        if not all(isinstance(r[k], str) and r[k].strip() for k in ("title", "section")) or r["severity"] not in ("HIGH", "MEDIUM", "LOW"):
            raise ValueError(f"Invalid rule metadata: {r['code']}")
        field = r.get("field")
        if check.startswith("tag_") and field not in ("owner", "team", "environment", "cost_center", "project", "data_classification"):
            raise ValueError(f"Invalid tag field: {r['code']}")
        if check == "field_equals" and (field not in ("encrypted", "public_access") or type(r.get("expected")) is not bool):
            raise ValueError(f"Invalid Boolean rule: {r['code']}")
        if check == "field_allowed" and field != "region":
            raise ValueError(f"Invalid region rule: {r['code']}")
        if check in ("tag_allowed", "field_allowed") and (not isinstance(r.get("allowed"), list) or not r["allowed"] or any(not isinstance(v, str) or not v for v in r["allowed"]) or len(set(r["allowed"])) != len(r["allowed"])):
            raise ValueError(f"Invalid allowed values: {r['code']}")
        if "types" in r and (not isinstance(r["types"], list) or not r["types"] or any(v not in TYPES for v in r["types"]) or len(set(r["types"])) != len(r["types"])):
            raise ValueError(f"Invalid resource types: {r['code']}")
        if "skip_missing" in r and type(r["skip_missing"]) is not bool:
            raise ValueError(f"Invalid missing-value policy: {r['code']}")
        if "environment" in r and (not isinstance(r["environment"], str) or not r["environment"]):
            raise ValueError(f"Invalid environment: {r['code']}")
        if check == "idle_within_days" and (type(r.get("days")) is not int or not 1 <= r["days"] <= 365):
            raise ValueError(f"Invalid idle limit: {r['code']}")
        if check in ("field_equals", "idle_within_days") and "types" not in r:
            raise ValueError(f"Missing resource types: {r['code']}")
    return rules


DEFINITIONS = load_rules()
RULES = [(r["code"], r["title"], r["severity"], r["section"]) for r in DEFINITIONS]


def normalize(row):
    out = dict(row)
    tags = {k: v.strip() or None for k, v in row["tags"].items()}
    for k in ("environment", "data_classification"):
        if tags.get(k):
            tags[k] = tags[k].lower()
    out["tags"] = tags
    return out


def evaluate(row):
    t = row["tags"]
    results = {}
    for rule in DEFINITIONS:
        check = rule["check"]
        if "types" in rule and row["type"] not in rule["types"]:
            value = None
        elif "environment" in rule and t.get("environment") != rule["environment"]:
            value = None
        elif check == "tag_present":
            value = bool(t.get(rule["field"]))
        elif check == "tag_allowed":
            tag = t.get(rule["field"])
            value = None if not tag and rule.get("skip_missing") else tag in rule["allowed"]
        elif check == "field_equals":
            value = row[rule["field"]] is rule["expected"]
        elif check == "field_allowed":
            value = row[rule["field"]] in rule["allowed"]
        else:
            value = (date.fromisoformat(str(row["snapshot_date"])) - date.fromisoformat(str(row["last_used"]))).days <= rule["days"]
        results[rule["code"]] = "NOT_APPLICABLE" if value is None else "PASS" if value else "FAIL"
    return results


def score(passed, failed):
    return round(100 * passed / (passed + failed), 2) if passed + failed else None


def quality_checks(rows, day, expected):
    def safe(fn):
        try:
            return bool(fn())
        except (KeyError, TypeError, ValueError, AttributeError):
            return False

    fields = {
        "resource_id",
        "type",
        "account",
        "region",
        "tags",
        "encrypted",
        "public_access",
        "created_at",
        "last_used",
        "snapshot_date",
    }
    checks = {
        "row_count": lambda: len(rows) == expected,
        "unique_identity": lambda: len({r["resource_id"] for r in rows}) == len(rows),
        "required_fields": lambda: all(fields <= r.keys() for r in rows),
        "file_date": lambda: all(r["snapshot_date"] == day.isoformat() for r in rows),
        "recognized_region_type": lambda: all(
            r["region"] in REGIONS and r["type"] in TYPES for r in rows
        ),
        "schema_and_dates": lambda: validate_snapshot(rows, day, expected) is None,
    }
    return {name: safe(fn) for name, fn in checks.items()}


def run(input_dir, start=None, end=None, expected=None):
    rules = load_rules()
    if rules != DEFINITIONS:
        raise ValueError("Rules changed after process startup; restart before running the pipeline")
    ruleset_sha256 = hashlib.sha256(json.dumps(rules, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    manifest = json.loads((input_dir / "manifest.json").read_text())
    expected = expected or manifest["resources_per_day"]
    loaded = skipped = 0
    with connect_database() as conn:
        conn.execute(Path("infra/schema.sql").read_text())
        previous_ruleset = conn.execute("SELECT sha256 FROM ruleset_history WHERE id=1").fetchone()
        if previous_ruleset and previous_ruleset[0] == EARLY_FILE_SHA256 and ruleset_sha256 == LEGACY_RULESET_SHA256:
            conn.execute("UPDATE ruleset_history SET sha256=%s WHERE id=1", (ruleset_sha256,))
            previous_ruleset = (ruleset_sha256,)
        if previous_ruleset and previous_ruleset[0] != ruleset_sha256:
            raise ValueError("Rules changed: use a fresh database to recompute historical Gold results")
        if not previous_ruleset and conn.execute("SELECT EXISTS(SELECT 1 FROM snapshots)").fetchone()[0] and ruleset_sha256 != LEGACY_RULESET_SHA256:
            raise ValueError("Existing history predates YAML rules; use a fresh database for changed rules")
        conn.execute("INSERT INTO ruleset_history(id,sha256) VALUES (1,%s) ON CONFLICT DO NOTHING", (ruleset_sha256,))
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO rules(code,title,severity,section) VALUES (%s,%s,%s,%s)
                ON CONFLICT(code) DO UPDATE SET title=excluded.title,severity=excluded.severity,section=excluded.section""",
                RULES,
            )
        conn.commit()
        for entry in manifest["snapshots"]:
            filename = Path(entry["file"]).name
            day = date.fromisoformat(Path(filename).stem)
            if (start and day < start) or (end and day > end):
                continue
            raw = (input_dir / filename).read_bytes()
            checksum = hashlib.sha256(raw).hexdigest()
            previous = conn.execute(
                "SELECT checksum FROM snapshots WHERE snapshot_date=%s", (day,)
            ).fetchone()
            if previous and previous[0] != checksum:
                # Preserve the quality record associated with the accepted history.
                raise ValueError("Conflicting historical partition; refusing overwrite")
            try:
                rows = json.loads(raw)
                parsed = isinstance(rows, list)
            except (json.JSONDecodeError, UnicodeDecodeError):
                rows, parsed = [], False
            checks = quality_checks(rows, day, expected)
            checks["source_checksum"] = checksum == entry["sha256"]
            checks["json_array"] = parsed
            known = dict(
                (r[0], r[1:])
                for r in conn.execute(
                    "SELECT resource_id,type,account,region,created_at FROM resources"
                ).fetchall()
            )
            checks["stable_identity"] = all(checks.values()) and all(
                r["resource_id"] not in known
                or known[r["resource_id"]]
                == (
                    r["type"],
                    r["account"],
                    r["region"],
                    date.fromisoformat(r["created_at"]),
                )
                for r in rows
            )
            with conn.cursor() as cur:
                cur.executemany(
                    """INSERT INTO quality_results(snapshot_date,check_name,passed,detail)
                    VALUES (%s,%s,%s,%s) ON CONFLICT(snapshot_date,check_name)
                    DO UPDATE SET passed=excluded.passed,detail=excluded.detail,checked_at=now()""",
                    [
                        (
                            day,
                            k,
                            v,
                            "Passed" if v else "Input rejected; inspect source file",
                        )
                        for k, v in checks.items()
                    ],
                )
            conn.commit()
            if not all(checks.values()):
                raise ValueError(f"Quality checks failed: {filename}")
            if previous:
                skipped += 1
                continue
            with conn.transaction():
                snapshot_id = conn.execute(
                    "INSERT INTO snapshots(snapshot_date,source_file,checksum,row_count) VALUES (%s,%s,%s,%s) RETURNING id",
                    (day, filename, checksum, len(rows)),
                ).fetchone()[0]
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO resources VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                        [
                            (
                                r["resource_id"],
                                r["type"],
                                r["account"],
                                r["region"],
                                r["created_at"],
                            )
                            for r in rows
                        ],
                    )
                    with cur.copy(
                        "COPY resource_snapshots(snapshot_id,resource_id,owner,team,environment,cost_center,project,data_classification,encrypted,public_access,last_used,tags) FROM STDIN"
                    ) as cp:
                        for raw_row in rows:
                            r = normalize(raw_row)
                            cp.write_row(
                                (
                                    snapshot_id,
                                    r["resource_id"],
                                    *(r["tags"].get(k) for k in TAG_NAMES),
                                    r["encrypted"],
                                    r["public_access"],
                                    r["last_used"],
                                    Jsonb(raw_row["tags"]),
                                )
                            )
                ids = dict(
                    conn.execute(
                        "SELECT resource_id,id FROM resource_snapshots WHERE snapshot_id=%s",
                        (snapshot_id,),
                    ).fetchall()
                )
                with conn.cursor().copy(
                    "COPY rule_results(resource_snapshot_id,rule_code,status) FROM STDIN"
                ) as cp:
                    for r in rows:
                        for code, status in evaluate(normalize(r)).items():
                            cp.write_row((ids[r["resource_id"]], code, status))
                conn.execute(
                    """INSERT INTO daily_compliance
                    SELECT s.snapshot_id,r.account,coalesce(s.team,'Unknown'),rr.rule_code,
                    count(*) FILTER(WHERE rr.status='PASS'),count(*) FILTER(WHERE rr.status='FAIL'),count(*) FILTER(WHERE rr.status='NOT_APPLICABLE')
                    FROM rule_results rr JOIN resource_snapshots s ON s.id=rr.resource_snapshot_id
                    JOIN resources r USING(resource_id) WHERE s.snapshot_id=%s
                    GROUP BY s.snapshot_id,r.account,coalesce(s.team,'Unknown'),rr.rule_code""",
                    (snapshot_id,),
                )
            conn.commit()
            loaded += 1
            print(
                f"Loaded {day}: {len(rows)} Silver / {len(rows) * len(RULES)} Gold checks",
                flush=True,
            )
    return {"loaded": loaded, "skipped": skipped}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=Path("data/bronze"))
    p.add_argument("--from-date", type=date.fromisoformat)
    p.add_argument("--to-date", type=date.fromisoformat)
    p.add_argument("--expected-resources", type=int)
    a = p.parse_args()
    print(run(a.input, a.from_date, a.to_date, a.expected_resources))
