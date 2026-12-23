"""Deterministic Bronze -> typed Silver -> Gold; no model or cloud calls."""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path

from psycopg.types.json import Jsonb
from backend.database import connect_database
from pipelines.generate_synthetic import validate_snapshot, TYPES, REGIONS, TAG_NAMES

RULES = [
    ("OWNER_REQUIRED", "Resource owner", "HIGH", "TAG-01"),
    ("TEAM_REQUIRED", "Team tag", "MEDIUM", "TAG-02"),
    ("ENV_REQUIRED", "Environment tag", "MEDIUM", "TAG-03"),
    ("ENV_ALLOWED", "Approved environment", "MEDIUM", "TAG-04"),
    ("COST_CENTER_REQUIRED", "Cost centre", "MEDIUM", "TAG-05"),
    ("PROJECT_REQUIRED", "Project tag", "LOW", "TAG-06"),
    ("PROD_CLASSIFICATION", "Production classification", "HIGH", "TAG-07"),
    ("BUCKET_ENCRYPTION", "Bucket encryption", "HIGH", "GOV-01"),
    ("VOLUME_ENCRYPTION", "Volume encryption", "HIGH", "GOV-02"),
    ("BUCKET_PRIVATE", "Private bucket", "HIGH", "GOV-03"),
    ("REGION_ALLOWED", "Approved region", "HIGH", "GOV-04"),
    ("IDLE_LIMIT", "Idle resource limit", "MEDIUM", "GOV-05"),
]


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
    kind = row["type"]
    env = t.get("environment")
    checks = [
        bool(t.get("owner")),
        bool(t.get("team")),
        bool(env),
        env in ("production", "staging", "development") if env else None,
        bool(t.get("cost_center")),
        bool(t.get("project")),
        t.get("data_classification") in ("public", "internal", "restricted")
        if env == "production"
        else None,
        row["encrypted"] is True if kind == "s3_bucket" else None,
        row["encrypted"] is True if kind == "ebs_volume" else None,
        row["public_access"] is False if kind == "s3_bucket" else None,
        row["region"] in ("ap-south-1", "ap-southeast-1"),
        (
            date.fromisoformat(str(row["snapshot_date"]))
            - date.fromisoformat(str(row["last_used"]))
        ).days
        <= 30
        if kind in ("ec2_instance", "ebs_volume")
        else None,
    ]
    return {
        rule[0]: "NOT_APPLICABLE" if value is None else "PASS" if value else "FAIL"
        for rule, value in zip(RULES, checks)
    }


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
    manifest = json.loads((input_dir / "manifest.json").read_text())
    expected = expected or manifest["resources_per_day"]
    loaded = skipped = 0
    with connect_database() as conn:
        conn.execute(Path("infra/schema.sql").read_text())
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO rules(code,title,severity,section) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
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
            previous = conn.execute(
                "SELECT checksum FROM snapshots WHERE snapshot_date=%s", (day,)
            ).fetchone()
            if previous:
                if previous[0] != checksum:
                    raise ValueError(
                        "Conflicting historical partition; refusing overwrite"
                    )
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
                f"Loaded {day}: {len(rows)} Silver / {len(rows) * 12} Gold checks",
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
