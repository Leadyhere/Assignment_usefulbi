"""Generate fictional cloud inventory; no cloud access, AI calls or real identities."""

import argparse
from copy import deepcopy
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import random

TYPES = ("s3_bucket", "ebs_volume", "ec2_instance")
REGIONS = ("ap-south-1", "ap-southeast-1", "us-east-1")
TEAMS = ("platform", "analytics", "applications", "operations")
TAG_NAMES = (
    "owner",
    "team",
    "environment",
    "cost_center",
    "project",
    "data_classification",
)
SCHEMA_VERSION = 1


def make_resources(count, start, rng):
    """Create stable identities and initial settings; some policy failures are intentional."""
    resources = []
    for index in range(count):
        kind = TYPES[index % len(TYPES)]
        created = start - timedelta(days=rng.randint(180, 730))
        tags = {
            "owner": f"demo-owner-{index % 60 + 1:03d}",
            "team": TEAMS[index % len(TEAMS)],
            "environment": rng.choice(
                ("production", "staging", "development", "sandbox")
            ),
            "cost_center": f"demo-cc-{index % 8 + 1:02d}",
            "project": f"demo-project-{index % 12 + 1:02d}",
            "data_classification": rng.choice(("public", "internal", "restricted")),
        }
        for key in TAG_NAMES:
            if rng.random() < 0.12:
                tags.pop(key)
        resources.append(
            {
                "resource_id": f"demo-{kind}-{index + 1:05d}",
                "type": kind,
                "account": f"demo-account-{index % 3 + 1:02d}",
                "region": rng.choice(REGIONS),
                "tags": tags,
                "encrypted": None if kind == "ec2_instance" else rng.random() >= 0.20,
                "public_access": kind == "s3_bucket" and rng.random() < 0.15,
                "created_at": created.isoformat(),
                "last_used": (start - timedelta(days=rng.randint(0, 120))).isoformat(),
            }
        )
    return resources


def advance_day(resources, day, rng):
    """Simulate activity, regressions and corrections; these are not approved app actions."""
    for index, resource in enumerate(resources):
        # A quarter of identities stay idle, so idle-resource examples persist.
        if index % 4 != 0 and rng.random() < 0.12:
            resource["last_used"] = day.isoformat()
        if rng.random() < 0.03:
            resource["tags"]["owner"] = f"demo-owner-{index % 60 + 1:03d}"
        if rng.random() < 0.01:
            resource["tags"].pop("owner", None)
        if resource["encrypted"] is not None and rng.random() < 0.02:
            resource["encrypted"] = not resource["encrypted"]
        if resource["type"] == "s3_bucket" and rng.random() < 0.02:
            resource["public_access"] = not resource["public_access"]


def iter_snapshots(count, days, start, seed):
    """Yield one independent day's records at a time, keeping memory use small."""
    rng = random.Random(seed)
    resources = make_resources(count, start, rng)
    for offset in range(days):
        day = start + timedelta(days=offset)
        if offset:
            advance_day(resources, day, rng)
        snapshot = deepcopy(resources)
        for resource in snapshot:
            resource["snapshot_date"] = day.isoformat()
        yield day, snapshot


def validate_snapshot(rows, day, count):
    """Check structural quality without rejecting intentional policy violations."""
    if len(rows) != count or len({row["resource_id"] for row in rows}) != count:
        raise ValueError("Wrong resource count or duplicate resource IDs")
    for row in rows:
        if row["snapshot_date"] != day.isoformat():
            raise ValueError("Snapshot date does not match its file")
        if row["type"] not in TYPES or row["region"] not in REGIONS:
            raise ValueError("Unrecognized resource type or region")
        if (
            not date.fromisoformat(row["created_at"])
            <= date.fromisoformat(row["last_used"])
            <= day
        ):
            raise ValueError("Resource dates are inconsistent")
        if not isinstance(row["tags"], dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in row["tags"].items()
        ):
            raise ValueError("Tags must be a string-to-string mapping")
        if type(row["public_access"]) is not bool:
            raise ValueError("Public access must be boolean")
        if row["type"] == "ec2_instance":
            if row["encrypted"] is not None:
                raise ValueError(
                    "Instance disk encryption is evaluated on its volume, not the instance"
                )
        elif type(row["encrypted"]) is not bool:
            raise ValueError("Storage encryption must be boolean")


def generate(output, count=3000, days=30, start=date(2026, 11, 1), seed=42):
    """Write reproducible JSON arrays, a small sample and a checksum manifest."""
    if count < 1 or days < 1:
        raise ValueError("Resources and days must both be positive")
    end = start + timedelta(days=days - 1)
    config = {
        "schema_version": SCHEMA_VERSION,
        "seed": seed,
        "resources_per_day": count,
        "days": days,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    output = Path(output)
    manifest_path = output / "manifest.json"
    if output.exists() and any(output.iterdir()):
        # Never mix datasets or silently overwrite an unrelated directory.
        if not manifest_path.exists():
            raise ValueError(
                "Output is not empty and has no dataset manifest; choose a new directory"
            )
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        if any(existing.get(key) != value for key, value in config.items()):
            raise ValueError(
                "Output has different generation parameters; choose a new directory"
            )
        expected = {"manifest.json", "sample.json"} | {
            f"{(start + timedelta(days=i)).isoformat()}.json" for i in range(days)
        }
        if not {item.name for item in output.iterdir()} <= expected:
            raise ValueError("Output contains unexpected files; choose a new directory")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        **config,
        "synthetic": True,
        "total_records": count * days,
        "snapshots": [],
    }
    for day, rows in iter_snapshots(count, days, start, seed):
        validate_snapshot(rows, day, count)
        # Valid JSON array with one compact resource per line, for readable diffs.
        content = (
            "[\n"
            + ",\n".join(json.dumps(row, sort_keys=True) for row in rows)
            + "\n]\n"
        ).encode()
        filename = f"{day.isoformat()}.json"
        (output / filename).write_bytes(content)
        manifest["snapshots"].append(
            {
                "file": filename,
                "records": len(rows),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
        if day == start:
            (output / "sample.json").write_text(
                json.dumps(rows[:10], indent=2) + "\n", encoding="utf-8"
            )
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resources", type=int, default=3000)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument(
        "--start-date", type=date.fromisoformat, default=date(2026, 11, 1)
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("data/bronze"))
    args = parser.parse_args()
    try:
        manifest = generate(
            args.output, args.resources, args.days, args.start_date, args.seed
        )
    except (ValueError, OSError) as error:
        parser.exit(1, f"Generation failed: {error}\n")
    print(
        f"Generated {manifest['total_records']:,} synthetic records in {manifest['days']} snapshots: {args.output}"
    )


if __name__ == "__main__":
    main()
