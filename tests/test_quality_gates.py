"""Additional end-to-end quality gates for the local ledger foundation.

These tests validate implemented local behavior only. They do not claim a live
CIH connection, historical-source authentication, or production receipt signing.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ledger import connect, ingest, search, summary


ROOT = Path(__file__).resolve().parents[1]


class QualityGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_path = Path(self.tmp.name) / "quality.sqlite3"
        self.db = connect(self.db_path)
        self.addCleanup(self.db.close)

    def law(self, **changes):
        item = {
            "jurisdiction_id": "fixture-jurisdiction",
            "civilization_name": "Synthetic fixture",
            "era": "Test era",
            "kind": "LAW",
            "title": "Synthetic rule",
            "text": "Synthetic test content only.",
            "source_url": "https://example.org/test-source",
            "source_license": "TEST ONLY",
            "as_of": "2026-12-15",
        }
        item.update(changes)
        return item

    def test_digest_matches_exact_utf8_text(self):
        item = self.law()
        result = ingest(self.db, item)
        expected = hashlib.sha256(item["text"].encode("utf-8")).hexdigest()
        self.assertEqual(result["sha256"], expected)

    def test_duplicate_retry_is_idempotent(self):
        item = self.law()
        self.assertTrue(ingest(self.db, item)["inserted"])
        self.assertFalse(ingest(self.db, item)["inserted"])
        self.assertEqual(summary(self.db), {"LAW": 1, "CENSUS": 0})

    def test_changed_content_is_a_distinct_record(self):
        self.assertTrue(ingest(self.db, self.law())["inserted"])
        self.assertTrue(ingest(self.db, self.law(text="A revised synthetic statement."))["inserted"])
        self.assertEqual(summary(self.db)["LAW"], 2)

    def test_census_requires_integer_year_and_nonnegative_population(self):
        valid = self.law(kind="CENSUS", target_year=-500, population=0)
        self.assertTrue(ingest(self.db, valid)["inserted"])
        for invalid in (
            self.law(kind="CENSUS", target_year=True, population=1),
            self.law(kind="CENSUS", target_year=2020, population=-1),
            self.law(kind="CENSUS", target_year=2020, population=True),
            self.law(kind="CENSUS", population=1),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    ingest(self.db, invalid)
        self.assertEqual(summary(self.db), {"LAW": 0, "CENSUS": 1})

    def test_rejects_unknown_kind_and_non_https_source(self):
        for invalid in (self.law(kind="CUSTOM"), self.law(source_url="http://example.org/source")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    ingest(self.db, invalid)
        self.assertEqual(summary(self.db), {"LAW": 0, "CENSUS": 0})

    def test_search_limit_is_bounded(self):
        with self.assertRaises(ValueError):
            search(self.db, "anything", limit=0)
        with self.assertRaises(ValueError):
            search(self.db, "anything", limit=101)
        with self.assertRaises(ValueError):
            search(self.db, " ")

    def test_database_survives_close_and_reopen(self):
        ingest(self.db, self.law())
        self.db.close()
        reopened = connect(self.db_path)
        try:
            self.assertEqual(summary(reopened), {"LAW": 1, "CENSUS": 0})
            self.assertEqual(search(reopened, "Synthetic")[0]["title"], "Synthetic rule")
        finally:
            reopened.close()

    def test_fixture_files_are_explicitly_synthetic_and_ingestable(self):
        for name, expected_kind in (("sample-law.json", "LAW"), ("sample-census.json", "CENSUS")):
            payload = json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))
            self.assertEqual(payload["kind"], expected_kind)
            self.assertIn("not a historical assertion", payload["civilization_name"])
            self.assertIn("TEST FIXTURE ONLY", payload["source_license"])
            self.assertTrue(ingest(self.db, payload)["inserted"])
        self.assertEqual(summary(self.db), {"LAW": 1, "CENSUS": 1})


if __name__ == "__main__":
    unittest.main()
