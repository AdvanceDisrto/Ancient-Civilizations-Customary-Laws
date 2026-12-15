import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from knowledge_infrastructure import (
    backup_database, cih_qualify, connect, editorial_review,
    get_record, revise, search_records, sign_receipt, submit, verify_receipt,
)


class KnowledgeInfrastructureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = connect(self.root / "knowledge.sqlite3")
        self.addCleanup(self.db.close)
        self.item = {
            "jurisdiction": {"name": "Test polity", "kind": "historical_polity", "region": "Test region"},
            "title": "Test customary rule", "record_type": "custom", "period": "c. 100 BCE",
            "language": "en", "content": "Synthetic content for test purposes.",
            "sources": [
                {"citation": "Synthetic archival test source", "locator": "box 1, item 2", "kind": "primary", "url": "https://example.org/source-a"},
                {"citation": "Synthetic scholarly test source", "locator": "page 10", "kind": "secondary", "url": "https://example.org/source-b"},
            ],
            "rights": {"status": "test_only", "permission": "synthetic fixture"},
        }

    def accepted_record(self):
        created = submit(self.db, self.item, "tester")
        rid, rev = created["record_id"], created["revision"]
        editorial_review(self.db, rid, rev, "human-editor", "EDITORIAL_ACCEPTED", "Test review completed.")
        decision = cih_qualify(self.db, rid, rev, "ACCEPTED", "test-policy-1", ["TEST_EVIDENCE"], "test-cih-authority-ref")
        return rid, rev, decision["receipt_payload"]

    def test_multi_source_provenance_and_registry(self):
        created = submit(self.db, self.item, "tester")
        record = get_record(self.db, created["record_id"])
        self.assertEqual(len(record["sources"]), 2)
        jurisdiction = self.db.execute("SELECT name,kind FROM jurisdictions").fetchone()
        self.assertEqual(tuple(jurisdiction), ("Test polity", "historical_polity"))

    def test_idempotency_and_conflicting_reuse(self):
        first = submit(self.db, self.item, "tester", "idem-1")
        replay = submit(self.db, self.item, "tester", "idem-1")
        self.assertTrue(replay["replayed"])
        self.assertEqual(first["record_id"], replay["record_id"])
        with self.assertRaises(ValueError):
            submit(self.db, dict(self.item, title="Different payload"), "tester", "idem-1")

    def test_revision_history_and_correction(self):
        created = submit(self.db, self.item, "tester")
        revised = dict(self.item, content="Corrected content after source review.")
        result = revise(self.db, created["record_id"], revised, "contributor")
        self.assertEqual(result["revision"], 2)
        count = self.db.execute("SELECT COUNT(*) FROM record_versions WHERE record_id=?", (created["record_id"],)).fetchone()[0]
        self.assertEqual(count, 2)
        self.assertEqual(get_record(self.db, created["record_id"])["content"], revised["content"])

    def test_human_editorial_gate_required_before_cih(self):
        created = submit(self.db, self.item, "tester")
        with self.assertRaises(ValueError):
            cih_qualify(self.db, created["record_id"], 1, "ACCEPTED", "p1", [], "authority")
        editorial_review(self.db, created["record_id"], 1, "editor", "HOLD", "Rights evidence missing.")
        with self.assertRaises(ValueError):
            cih_qualify(self.db, created["record_id"], 1, "ACCEPTED", "p1", [], "authority")

    def test_signed_receipt_and_independent_tamper_detection(self):
        _, _, payload = self.accepted_record()
        key = Ed25519PrivateKey.generate()
        private_path = self.root / "signing.pem"
        private_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        signed = sign_receipt(self.db, payload, str(private_path))
        self.assertTrue(verify_receipt(signed))
        tampered = dict(signed, payload=dict(signed["payload"], record_id="rec-forged"))
        self.assertFalse(verify_receipt(tampered))

    def test_search_returns_only_cih_accepted_records(self):
        rid, _, _ = self.accepted_record()
        submit(self.db, dict(self.item, title="Unreviewed hidden record"), "tester")
        self.assertEqual(search_records(self.db, "Test customary")[0]["id"], rid)
        self.assertEqual(search_records(self.db, "Unreviewed"), [])

    def test_backup_integrity_and_restore(self):
        submit(self.db, self.item, "tester")
        backup = self.root / "backup.sqlite3"
        result = backup_database(self.db, str(backup))
        self.assertEqual(result["integrity"], "PASS")
        restored = connect(backup)
        try:
            self.assertEqual(restored.execute("SELECT COUNT(*) FROM records").fetchone()[0], 1)
        finally:
            restored.close()

    def test_missing_rights_or_sources_rejected(self):
        with self.assertRaises(ValueError):
            submit(self.db, dict(self.item, sources=[]), "tester")
        with self.assertRaises(ValueError):
            submit(self.db, dict(self.item, rights=None), "tester")


if __name__ == "__main__":
    unittest.main()
