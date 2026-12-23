"""Behaviour tests using only Python's standard library."""

from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pipelines.generate_synthetic import generate, iter_snapshots, validate_snapshot


class GeneratorTests(unittest.TestCase):
    def test_history_has_stable_identities_and_valid_dates(self):
        snapshots = list(iter_snapshots(90, 30, date(2026, 11, 1), 42))
        first = snapshots[0][1]
        for day, rows in snapshots:
            validate_snapshot(rows, day, 90)
            for original, current in zip(first, rows):
                for field in ("resource_id", "type", "account", "region", "created_at"):
                    self.assertEqual(original[field], current[field])
        self.assertTrue(
            any(
                a["tags"] != b["tags"] or a["encrypted"] != b["encrypted"]
                for a, b in zip(first, snapshots[-1][1])
            )
        )
        for (_, previous), (_, current) in zip(snapshots, snapshots[1:]):
            self.assertTrue(
                all(a["last_used"] <= b["last_used"] for a, b in zip(previous, current))
            )

    def test_same_seed_same_bytes_and_rerun_no_duplicates(self):
        with TemporaryDirectory() as temp:
            a, b = Path(temp) / "a", Path(temp) / "b"
            generate(a, 12, 3)
            generate(b, 12, 3)
            original = {path.name: path.read_bytes() for path in a.iterdir()}
            self.assertEqual(
                original, {path.name: path.read_bytes() for path in b.iterdir()}
            )
            generate(a, 12, 3)
            self.assertEqual(
                original, {path.name: path.read_bytes() for path in a.iterdir()}
            )

    def test_clone_with_manifest_and_sample_can_regenerate(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / "data"
            original = generate(target, 12, 2)
            for snapshot in original["snapshots"]:
                (target / snapshot["file"]).unlink()
            restored = generate(target, 12, 2)
            self.assertEqual(original, restored)

    def test_different_seed_changes_history(self):
        a = list(iter_snapshots(12, 3, date(2026, 11, 1), 42))
        b = list(iter_snapshots(12, 3, date(2026, 11, 1), 43))
        self.assertNotEqual(a, b)

    def test_dataset_contains_policy_passes_and_failures(self):
        rows = next(iter_snapshots(3000, 1, date(2026, 11, 1), 42))[1]
        for condition in (
            lambda r: "owner" in r["tags"],
            lambda r: r["public_access"],
            lambda r: r["region"] == "us-east-1",
            lambda r: r["last_used"] < "2026-10-02",
        ):
            self.assertTrue(any(condition(r) for r in rows))
            self.assertTrue(any(not condition(r) for r in rows))
        storage = [r for r in rows if r["encrypted"] is not None]
        self.assertEqual({r["encrypted"] for r in storage}, {True, False})

    def test_invalid_counts_and_conflicting_directory_are_rejected(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / "data"
            for count, days in ((0, 1), (1, 0), (-1, 2)):
                with self.assertRaises(ValueError):
                    generate(target, count, days)
            generate(target, 12, 2)
            with self.assertRaises(ValueError):
                generate(target, 13, 2)
            (target / "keep.txt").write_text("unrelated")
            with self.assertRaises(ValueError):
                generate(target, 12, 2)
            self.assertEqual((target / "keep.txt").read_text(), "unrelated")

    def test_validator_rejects_duplicates_dates_and_bad_types(self):
        day, rows = next(iter_snapshots(3, 1, date(2026, 11, 1), 42))
        for field, bad in (
            ("snapshot_date", "2026-11-02"),
            ("last_used", "2030-01-01"),
            ("encrypted", "true"),
            ("region", "invalid"),
            ("public_access", 1),
        ):
            changed = json.loads(json.dumps(rows))
            changed[0][field] = bad
            with self.assertRaises(ValueError):
                validate_snapshot(changed, day, 3)
        with self.assertRaises(ValueError):
            validate_snapshot([rows[0]] * 3, day, 3)


if __name__ == "__main__":
    unittest.main()
