# CIH-Governed Global Knowledge Infrastructure

**Status:** local reference service and CI contract. A live CIH deployment, trusted production signing key, public internet deployment, global completeness, and independent institutional trust roots are not implied.

## Authority model

The autonomous CIH™ is the governing and enforcement authority. VPU™ and other verification mechanisms are internal CIH mechanisms, not separate authorities. The public API is a narrow submission/status boundary; it must not expose CIH internals, private policies, model weights, or signing keys.

The reference workflow is:

`SUBMITTED → HUMAN EDITORIAL REVIEW → CIH QUALIFICATION → ACCEPTED | HOLD | REJECTED`

Human editorial acceptance is a prerequisite, not a substitute for CIH qualification. Only the protected CIH decision route can set final ACCEPTED status. A receipt is issued only for final ACCEPTED. If the signing key is unavailable, no receipt is created.

## Implemented foundations

1. **Multi-source provenance:** each revision stores multiple classified source citations, locators and optional HTTPS URLs, plus a rights declaration.
2. **Jurisdiction registry:** hierarchical jurisdiction rows support parent identifiers, type, region and metadata. This is not yet a complete world gazetteer.
3. **Versioning and corrections:** revisions are immutable rows; corrections create a new current revision while preserving prior versions.
4. **Human editorial qualification:** reviewer identity, decision and rationale are recorded.
5. **CIH-controlled final state:** protected CIH API token is required for ACCEPTED/HOLD/REJECTED decisions. CIH qualification is blocked until editorial acceptance.
6. **Signed iReceipt™:** Ed25519 signs canonical JSON binding record/revision, content digest, source-manifest digest, rights digest, CIH decision reference, policy version and issuance time.
7. **Independent verification:** signature verification detects payload tampering. A public key bundled with a receipt does not establish signer identity; production must pin keys through an independently governed trust registry.
8. **Contributor API:** standard-library HTTP service exposes contribution, revision, editorial, CIH, record, search and receipt routes.
9. **Search:** public search returns only CIH-accepted current revisions.
10. **Backup/recovery:** SQLite online backup, integrity check and SHA-256 digest. Independent off-site replication is not implemented.

## Run locally

```bash
python -m pip install -r requirements.txt
python knowledge_infrastructure.py serve --db knowledge.sqlite3 --host 127.0.0.1 --port 8080
```

Set deployment secrets outside source control:

- `CONTRIBUTOR_API_TOKEN`
- `EDITOR_API_TOKEN`
- `CIH_API_TOKEN`
- `IRECEIPT_PRIVATE_KEY_PEM` — filesystem path to an Ed25519 PEM private key

Generate a development keypair with:

```bash
python knowledge_infrastructure.py keygen
```

Never use a development key as a production trust root.

## API

- `POST /v1/contributions` — contributor bearer token; optional `Idempotency-Key`.
- `POST /v1/records/{id}/revisions` — contributor bearer token.
- `POST /v1/records/{id}/editorial` — editor bearer token.
- `POST /v1/records/{id}/cih` — CIH bearer token; requires editorial acceptance.
- `GET /v1/records/{id}` — current record.
- `GET /v1/search?q=...` — accepted records only.
- `GET /v1/receipts/{id}` — signed receipt, if issued.

The included HTTP server is a development reference, not an internet-hardened gateway. Deploy behind TLS termination, rate limits, request filtering, secret management and audit monitoring before public exposure.

## Receipt semantics

Receipts use Ed25519 over canonical UTF-8 JSON (sorted keys, compact separators). Independent verification establishes that the payload was signed by the corresponding private key and has not been modified. It does not prove historical truth, source authenticity, rights ownership, or CIH identity. Production requires a separately administered key registry, key rotation/revocation, and validation of a signed CIH decision assertion. The current reference route records a CIH authority reference; it does not independently authenticate a live CIH signature.

## Backup

```bash
python knowledge_infrastructure.py backup --db knowledge.sqlite3 --out backups/knowledge.sqlite3
```

The backup command uses SQLite's online backup API, runs `PRAGMA integrity_check`, and emits a SHA-256 digest. Restore drills and off-site replication remain deployment responsibilities.

## Release gates still open

- Real CIH service integration and cryptographically authenticated CIH decision assertion.
- Independent trust-root registry, revocation and rotation policy.
- Authenticated public deployment with TLS, rate limiting, abuse controls and audit logs.
- Production migration strategy and database concurrency/load tests.
- Off-site replication, recovery-point/recovery-time objectives and scheduled restore drills.
- Curated, source-verified jurisdiction/civilization gazetteer and multilingual discovery.
- Editorial governance, reviewer onboarding and appeal process.
- Privacy, culturally restricted knowledge and takedown workflows.
