"""CIH-governed historical knowledge infrastructure reference service.

Local-first reference implementation. The CIH decision endpoint is a protected
integration boundary; this service does not impersonate or emulate the CIH.
Requires cryptography for Ed25519 receipt signing and verification.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sqlite3
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS jurisdictions (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
 parent_id TEXT REFERENCES jurisdictions(id), region TEXT, start_year INTEGER,
 end_year INTEGER, metadata_json TEXT NOT NULL DEFAULT '{}',
 created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS records (
 id TEXT PRIMARY KEY, jurisdiction_id TEXT NOT NULL REFERENCES jurisdictions(id),
 current_revision INTEGER NOT NULL, state TEXT NOT NULL,
 created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS record_versions (
 record_id TEXT NOT NULL REFERENCES records(id), revision INTEGER NOT NULL,
 title TEXT NOT NULL, record_type TEXT NOT NULL, period TEXT NOT NULL,
 language TEXT NOT NULL, content TEXT NOT NULL, uncertainty TEXT,
 sources_json TEXT NOT NULL, rights_json TEXT NOT NULL,
 content_sha256 TEXT NOT NULL, submitted_by TEXT,
 created_at INTEGER NOT NULL,
 PRIMARY KEY(record_id,revision)
);
CREATE TABLE IF NOT EXISTS editorial_reviews (
 id TEXT PRIMARY KEY, record_id TEXT NOT NULL, revision INTEGER NOT NULL,
 reviewer TEXT NOT NULL, decision TEXT NOT NULL, rationale TEXT NOT NULL,
 created_at INTEGER NOT NULL,
 FOREIGN KEY(record_id,revision) REFERENCES record_versions(record_id,revision)
);
CREATE TABLE IF NOT EXISTS cih_decisions (
 id TEXT PRIMARY KEY, record_id TEXT NOT NULL, revision INTEGER NOT NULL,
 decision TEXT NOT NULL, policy_version TEXT NOT NULL, reason_codes_json TEXT NOT NULL,
 authority_ref TEXT NOT NULL, created_at INTEGER NOT NULL,
 FOREIGN KEY(record_id,revision) REFERENCES record_versions(record_id,revision)
);
CREATE TABLE IF NOT EXISTS receipts (
 id TEXT PRIMARY KEY, record_id TEXT NOT NULL, revision INTEGER NOT NULL,
 payload_json TEXT NOT NULL, signature_b64 TEXT NOT NULL, public_key_b64 TEXT NOT NULL,
 algorithm TEXT NOT NULL, created_at INTEGER NOT NULL,
 FOREIGN KEY(record_id,revision) REFERENCES record_versions(record_id,revision)
);
CREATE TABLE IF NOT EXISTS idempotency (
 key TEXT PRIMARY KEY, request_sha256 TEXT NOT NULL, record_id TEXT NOT NULL,
 created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_records_state ON records(state);
CREATE INDEX IF NOT EXISTS idx_versions_title ON record_versions(title);
CREATE INDEX IF NOT EXISTS idx_sources_json ON record_versions(sources_json);
"""

RECORD_TYPES = {"law", "custom", "rule", "census", "translation", "interpretation", "other"}
REVIEW_DECISIONS = {"EDITORIAL_ACCEPTED", "HOLD", "REJECTED"}
CIH_DECISIONS = {"ACCEPTED", "HOLD", "REJECTED"}


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def connect(db_path: str | Path) -> sqlite3.Connection:
    db = sqlite3.connect(str(db_path))
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def validate_submission(item: dict) -> None:
    required = ("jurisdiction", "title", "record_type", "period", "language", "content", "sources", "rights")
    if not isinstance(item, dict) or any(k not in item for k in required):
        raise ValueError("missing required contribution fields")
    jurisdiction = item["jurisdiction"]
    if isinstance(jurisdiction, str):
        if not jurisdiction.strip():
            raise ValueError("jurisdiction must be a non-empty string")
    elif isinstance(jurisdiction, dict):
        if not isinstance(jurisdiction.get("name"), str) or not jurisdiction["name"].strip():
            raise ValueError("jurisdiction.name must be a non-empty string")
        if jurisdiction.get("parent_id") is not None and not isinstance(jurisdiction["parent_id"], str):
            raise ValueError("jurisdiction.parent_id must be a string")
        if not isinstance(jurisdiction.get("metadata", {}), dict):
            raise ValueError("jurisdiction.metadata must be an object")
    else:
        raise ValueError("jurisdiction must be a name or object")
    for key in ("title", "record_type", "period", "language", "content"):
        if not isinstance(item[key], str) or not item[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if item["record_type"] not in RECORD_TYPES:
        raise ValueError("unsupported record_type")
    if not isinstance(item["sources"], list) or not item["sources"]:
        raise ValueError("at least one source is required")
    for source in item["sources"]:
        if not isinstance(source, dict) or not all(isinstance(source.get(k), str) and source[k].strip() for k in ("citation", "locator", "kind")):
            raise ValueError("each source requires citation, locator and kind")
        if source["kind"] not in {"primary", "secondary", "oral", "other"}:
            raise ValueError("invalid source kind")
        url = source.get("url")
        if url is not None and (not isinstance(url, str) or not url.startswith("https://")):
            raise ValueError("source URLs must use HTTPS")
    if not isinstance(item["rights"], (dict, str)):
        raise ValueError("rights must be a declaration object or string")


def ensure_jurisdiction(db: sqlite3.Connection, item: dict) -> str:
    value = item["jurisdiction"]
    if isinstance(value, str):
        name, jid, kind, parent, region, metadata = value, "jur-" + digest(value.encode())[:24], "unspecified", None, None, {}
    elif isinstance(value, dict):
        name = value.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("jurisdiction.name is required")
        jid = value.get("id") or "jur-" + digest(canonical(value))[:24]
        kind, parent, region = value.get("kind", "unspecified"), value.get("parent_id"), value.get("region")
        metadata = value.get("metadata", {})
    else:
        raise ValueError("jurisdiction must be a name or object")
    db.execute(
        """INSERT OR IGNORE INTO jurisdictions
        (id,name,kind,parent_id,region,metadata_json,created_at) VALUES(?,?,?,?,?,?,?)""",
        (jid, name, kind, parent, region, canonical(metadata).decode(), int(time.time())),
    )
    return jid


def submit(db: sqlite3.Connection, item: dict, contributor: str, idempotency_key: str | None = None) -> dict:
    validate_submission(item)
    now = int(time.time())
    payload_hash = digest(canonical(item))
    with db:
        if idempotency_key:
            previous = db.execute("SELECT * FROM idempotency WHERE key=?", (idempotency_key,)).fetchone()
            if previous:
                if previous["request_sha256"] != payload_hash:
                    raise ValueError("idempotency key reused with different content")
                return {"record_id": previous["record_id"], "state": "SUBMITTED", "replayed": True}
        jid = ensure_jurisdiction(db, item)
        rid = "rec-" + uuid.uuid4().hex
        content_hash = digest(item["content"].encode("utf-8"))
        db.execute("INSERT INTO records VALUES(?,?,?,?,?,?)", (rid, jid, 1, "SUBMITTED", now, now))
        db.execute(
            """INSERT INTO record_versions
            (record_id,revision,title,record_type,period,language,content,uncertainty,
             sources_json,rights_json,content_sha256,submitted_by,created_at)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (rid, 1, item["title"], item["record_type"], item["period"], item["language"],
             item["content"], item.get("uncertainty"), canonical(item["sources"]).decode(),
             canonical(item["rights"]).decode(), content_hash, contributor, now),
        )
        if idempotency_key:
            db.execute("INSERT INTO idempotency VALUES(?,?,?,?)", (idempotency_key, payload_hash, rid, now))
    return {"record_id": rid, "revision": 1, "state": "SUBMITTED", "content_sha256": content_hash, "replayed": False}


def revise(db: sqlite3.Connection, record_id: str, item: dict, contributor: str) -> dict:
    validate_submission(item)
    now = int(time.time())
    with db:
        record = db.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
        if not record:
            raise KeyError("record not found")
        jid = ensure_jurisdiction(db, item)
        revision = record["current_revision"] + 1
        content_hash = digest(item["content"].encode("utf-8"))
        db.execute(
            """INSERT INTO record_versions
            (record_id,revision,title,record_type,period,language,content,uncertainty,
             sources_json,rights_json,content_sha256,submitted_by,created_at)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (record_id, revision, item["title"], item["record_type"], item["period"], item["language"],
             item["content"], item.get("uncertainty"), canonical(item["sources"]).decode(),
             canonical(item["rights"]).decode(), content_hash, contributor, now),
        )
        db.execute("UPDATE records SET jurisdiction_id=?,current_revision=?,state='SUBMITTED',updated_at=? WHERE id=?",
                   (jid, revision, now, record_id))
    return {"record_id": record_id, "revision": revision, "state": "SUBMITTED", "content_sha256": content_hash}


def editorial_review(db: sqlite3.Connection, record_id: str, revision: int, reviewer: str, decision: str, rationale: str) -> dict:
    if decision not in REVIEW_DECISIONS or not rationale.strip():
        raise ValueError("valid editorial decision and rationale are required")
    now = int(time.time())
    with db:
        row = db.execute("SELECT current_revision FROM records WHERE id=?", (record_id,)).fetchone()
        if not row or row["current_revision"] != revision:
            raise ValueError("review must target the current record revision")
        db.execute("INSERT INTO editorial_reviews VALUES(?,?,?,?,?,?,?)",
                   ("rev-" + uuid.uuid4().hex, record_id, revision, reviewer, decision, rationale, now))
        db.execute("UPDATE records SET state=?,updated_at=? WHERE id=?",
                   (decision, now, record_id))
    return {"record_id": record_id, "revision": revision, "state": decision}


def cih_qualify(db: sqlite3.Connection, record_id: str, revision: int, decision: str,
                policy_version: str, reason_codes: list[str], authority_ref: str) -> dict:
    if decision not in CIH_DECISIONS or not policy_version.strip() or not authority_ref.strip():
        raise ValueError("CIH decision, policy version and authority reference are required")
    now = int(time.time())
    with db:
        record = db.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
        if not record or record["current_revision"] != revision:
            raise ValueError("CIH decision must target current revision")
        if record["state"] != "EDITORIAL_ACCEPTED":
            raise ValueError("CIH qualification requires editorial acceptance")
        version = db.execute("SELECT * FROM record_versions WHERE record_id=? AND revision=?",
                             (record_id, revision)).fetchone()
        decision_id = "cih-" + uuid.uuid4().hex
        db.execute("INSERT INTO cih_decisions VALUES(?,?,?,?,?,?,?,?)",
                   (decision_id, record_id, revision, decision, policy_version,
                    canonical(reason_codes).decode(), authority_ref, now))
        db.execute("UPDATE records SET state=?,updated_at=? WHERE id=?",
                   (decision, now, record_id))
        receipt = None
        if decision == "ACCEPTED":
            receipt = build_receipt_payload(record, version, decision_id, policy_version, now)
    return {"record_id": record_id, "revision": revision, "state": decision, "receipt_payload": receipt}


def build_receipt_payload(record: sqlite3.Row, version: sqlite3.Row, decision_id: str,
                          policy_version: str, issued_at: int) -> dict:
    return {
        "receipt_type": "iReceipt",
        "receipt_version": "1.0",
        "record_id": record["id"],
        "revision": version["revision"],
        "content_sha256": version["content_sha256"],
        "sources_sha256": digest(version["sources_json"].encode()),
        "rights_sha256": digest(version["rights_json"].encode()),
        "cih_decision_id": decision_id,
        "policy_version": policy_version,
        "decision": "ACCEPTED",
        "issued_at": issued_at,
    }


def sign_receipt(db: sqlite3.Connection, payload: dict, private_key_path: str) -> dict:
    key_bytes = Path(private_key_path).read_bytes()
    private_key = serialization.load_pem_private_key(key_bytes, password=None)
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("receipt signing key must be Ed25519")
    message = canonical(payload)
    signature = private_key.sign(message)
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
    rid = "irec-" + uuid.uuid4().hex
    with db:
        db.execute("INSERT INTO receipts VALUES(?,?,?,?,?,?,?,?)",
                   (rid, payload["record_id"], payload["revision"], message.decode(),
                    base64.b64encode(signature).decode(), base64.b64encode(public_bytes).decode(),
                    "Ed25519", int(time.time())))
    return {"receipt_id": rid, "payload": payload, "signature": base64.b64encode(signature).decode(),
            "public_key": base64.b64encode(public_bytes).decode(), "algorithm": "Ed25519"}


def verify_receipt(receipt: dict) -> bool:
    if receipt.get("algorithm") != "Ed25519":
        return False
    payload = receipt.get("payload")
    if not isinstance(payload, dict) or payload.get("decision") != "ACCEPTED":
        return False
    try:
        public = Ed25519PublicKey.from_public_bytes(base64.b64decode(receipt["public_key"], validate=True))
        public.verify(base64.b64decode(receipt["signature"], validate=True), canonical(payload))
        return True
    except Exception:
        return False


def get_record(db: sqlite3.Connection, record_id: str) -> dict | None:
    row = db.execute("SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
    if not row:
        return None
    version = db.execute("SELECT * FROM record_versions WHERE record_id=? AND revision=?",
                         (record_id, row["current_revision"])).fetchone()
    return {"id": row["id"], "jurisdiction_id": row["jurisdiction_id"], "revision": row["current_revision"],
            "state": row["state"], "title": version["title"], "record_type": version["record_type"],
            "period": version["period"], "language": version["language"], "content": version["content"],
            "content_sha256": version["content_sha256"], "sources": json.loads(version["sources_json"]),
            "rights": json.loads(version["rights_json"])}


def search_records(db: sqlite3.Connection, query: str, limit: int = 25) -> list[dict]:
    if not query.strip() or not 1 <= limit <= 100:
        raise ValueError("query required and limit must be 1..100")
    rows = db.execute(
        """SELECT r.id,r.state,v.revision,v.title,v.record_type,v.period,v.language,v.content_sha256
        FROM records r JOIN record_versions v ON v.record_id=r.id AND v.revision=r.current_revision
        WHERE r.state='ACCEPTED' AND (v.title LIKE ? OR v.content LIKE ? OR v.period LIKE ?)
        ORDER BY v.title LIMIT ?""", (f"%{query}%", f"%{query}%", f"%{query}%", limit)).fetchall()
    return [dict(row) for row in rows]


def backup_database(db: sqlite3.Connection, destination: str) -> dict:
    target = sqlite3.connect(destination)
    try:
        db.backup(target)
        target.execute("PRAGMA integrity_check")
        result = target.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"backup integrity check failed: {result}")
    finally:
        target.close()
    data = Path(destination).read_bytes()
    return {"path": destination, "sha256": digest(data), "bytes": len(data), "integrity": "PASS"}


def json_response(handler, status: int, payload: dict | list) -> None:
    raw = canonical(payload)
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def serve(db_path: str, host: str, port: int) -> None:
    contributor_token = os.environ.get("CONTRIBUTOR_API_TOKEN", "")
    editor_token = os.environ.get("EDITOR_API_TOKEN", "")
    cih_token = os.environ.get("CIH_API_TOKEN", "")
    private_key = os.environ.get("IRECEIPT_PRIVATE_KEY_PEM", "")

    class Handler(BaseHTTPRequestHandler):
        def auth(self, token: str) -> bool:
            return bool(token) and self.headers.get("Authorization") == "Bearer " + token

        def body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("request body must be between 1 byte and 1 MB")
            return json.loads(self.rfile.read(length))

        def do_GET(self):
            parsed = urlparse(self.path)
            db = connect(db_path)
            try:
                if parsed.path.startswith("/v1/records/"):
                    result = get_record(db, parsed.path.rsplit("/", 1)[-1])
                    # Pending, held and rejected submissions are not public records.
                    if result and result["state"] != "ACCEPTED":
                        result = None
                    json_response(self, 200 if result else 404, result or {"error": "not_found"})
                elif parsed.path == "/v1/search":
                    params = parse_qs(parsed.query)
                    result = search_records(db, params.get("q", [""])[0], int(params.get("limit", ["25"])[0]))
                    json_response(self, 200, {"results": result})
                elif parsed.path.startswith("/v1/receipts/"):
                    rid = parsed.path.rsplit("/", 1)[-1]
                    row = db.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
                    if not row:
                        json_response(self, 404, {"error": "receipt_not_issued"})
                    else:
                        payload = json.loads(row["payload_json"])
                        json_response(self, 200, {"receipt_id": rid, "payload": payload,
                            "signature": row["signature_b64"], "public_key": row["public_key_b64"],
                            "algorithm": row["algorithm"]})
                else:
                    json_response(self, 404, {"error": "not_found"})
            except (ValueError, json.JSONDecodeError) as exc:
                json_response(self, 400, {"error": str(exc)})
            finally:
                db.close()

        def do_POST(self):
            db = connect(db_path)
            try:
                item = self.body()
                if self.path == "/v1/contributions":
                    if not self.auth(contributor_token):
                        return json_response(self, 401, {"error": "unauthorized"})
                    result = submit(db, item, "api-contributor", self.headers.get("Idempotency-Key"))
                    return json_response(self, 201, result)
                if self.path.startswith("/v1/records/") and self.path.endswith("/revisions"):
                    if not self.auth(contributor_token):
                        return json_response(self, 401, {"error": "unauthorized"})
                    rid = self.path.split("/")[3]
                    return json_response(self, 201, revise(db, rid, item, "api-contributor"))
                if self.path.startswith("/v1/records/") and self.path.endswith("/editorial"):
                    if not self.auth(editor_token):
                        return json_response(self, 401, {"error": "unauthorized"})
                    rid = self.path.split("/")[3]
                    result = editorial_review(db, rid, int(item["revision"]), item.get("reviewer", "editor"),
                                              item["decision"], item["rationale"])
                    return json_response(self, 200, result)
                if self.path.startswith("/v1/records/") and self.path.endswith("/cih"):
                    if not self.auth(cih_token):
                        return json_response(self, 401, {"error": "unauthorized"})
                    if item.get("decision") == "ACCEPTED":
                        if not private_key:
                            return json_response(self, 503, {"error": "receipt_signing_key_unavailable"})
                        signing_key = serialization.load_pem_private_key(Path(private_key).read_bytes(), password=None)
                        if not isinstance(signing_key, Ed25519PrivateKey):
                            return json_response(self, 503, {"error": "receipt_signing_key_invalid"})
                    rid = self.path.split("/")[3]
                    result = cih_qualify(db, rid, int(item["revision"]), item["decision"],
                                         item["policy_version"], item.get("reason_codes", []),
                                         item["authority_ref"])
                    receipt = None
                    if result["receipt_payload"] is not None:
                        receipt = sign_receipt(db, result["receipt_payload"], private_key)
                    result["receipt_payload"] = None
                    result["receipt"] = receipt
                    return json_response(self, 200, result)
                json_response(self, 404, {"error": "not_found"})
            except KeyError as exc:
                json_response(self, 404, {"error": str(exc)})
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                json_response(self, 400, {"error": str(exc)})
            finally:
                db.close()

        def log_message(self, fmt, *args):
            print("knowledge-api:", fmt % args)

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Knowledge API listening on http://{host}:{port}")
    server.serve_forever()


def generate_keypair(private_path: str, public_path: str) -> None:
    key = Ed25519PrivateKey.generate()
    Path(private_path).write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    Path(public_path).write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    os.chmod(private_path, 0o600)


def main() -> None:
    parser = argparse.ArgumentParser(description="CIH-governed knowledge infrastructure")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("serve"); p.add_argument("--db", default="knowledge.sqlite3")
    p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8080)
    p = sub.add_parser("keygen"); p.add_argument("--private", default="ireceipt-ed25519-private.pem")
    p.add_argument("--public", default="ireceipt-ed25519-public.pem")
    p = sub.add_parser("backup"); p.add_argument("--db", default="knowledge.sqlite3")
    p.add_argument("--out", required=True)
    p = sub.add_parser("verify"); p.add_argument("receipt_json")
    args = parser.parse_args()
    if args.command == "keygen":
        generate_keypair(args.private, args.public)
    elif args.command == "verify":
        receipt = json.loads(Path(args.receipt_json).read_text(encoding="utf-8"))
        valid = verify_receipt(receipt)
        print(json.dumps({"valid": valid, "algorithm": receipt.get("algorithm")}, indent=2))
        if not valid:
            raise SystemExit(1)
    elif args.command == "backup":
        db = connect(args.db)
        try: print(json.dumps(backup_database(db, args.out), indent=2))
        finally: db.close()
    else:
        serve(args.db, args.host, args.port)


if __name__ == "__main__":
    main()
