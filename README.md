# Ancient Civilizations & Customary Laws

**Open knowledge · Global participation · Source-aware records · Verifiable provenance**

A public, community-driven project to collect, describe, preserve and make discoverable historical laws, rules, customary practices and census records from societies across the world and across time.

> **Important:** This repository is a research and educational resource, not legal advice, a legal database of current law, or an official authority. Historical coverage is incomplete and will remain subject to source availability, interpretation and community review.

## What this project is building

- A structured catalogue of historical legal and customary material.
- A provenance-first local ledger for source-attributed LAW and CENSUS records.
- A contribution process for historians, researchers, translators, archivists and communities.
- A common record model that preserves dates, jurisdictions, languages, rights and uncertainty.
- A future, controlled integration boundary for iNNOVULIS™ CIH™ qualification.

The goal is not to flatten different cultures into one legal system. Records should preserve their own language, context, terminology, jurisdiction and disagreements.

## Current repository capabilities

The current Python implementation is a dependency-free, local SQLite foundation:

| Capability | Current implementation |
|---|---|
| Local database | SQLite via `ledger.py` |
| Record types | `LAW` and `CENSUS` |
| Provenance fields | Source URL, source license, as-of date |
| Integrity | SHA-256 digest of record text |
| Duplicate handling | Database uniqueness constraint and idempotent insert |
| Search | Title/text substring search |
| Summary | Counts by record type |
| Tests | Python standard-library `unittest` |
| CI | GitHub Actions workflows |

This is a research ledger foundation, not yet a complete global archive, public search service, legal research product or production API. The JSON schemas describe contribution and ingestion contracts; see the compatibility notes in [Data model](docs/DATA_MODEL.md).

## Quick start

Requirements: Python 3.11 or newer. No third-party Python packages are required for the current ledger and tests.

```bash
git clone https://github.com/AdvanceDisrto/Ancient-Civilizations-Customary-Laws.git
cd Ancient-Civilizations-Customary-Laws
python -m unittest discover -s tests -v
python -m compileall -q ledger.py tests
```

### Ingest a record

Use the sample fixture as a clearly synthetic test record:

```bash
python ledger.py --db ledger.sqlite3 ingest examples/sample-law.json
```

### Search and summarize

```bash
python ledger.py --db ledger.sqlite3 search property
python ledger.py --db ledger.sqlite3 summary
```

The sample uses a reserved example domain and test-only rights label. It is not a historical claim and must not be cited as evidence.

## Repository map

```text
.
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── workflows/
│   └── pull_request_template.md
├── docs/
│   ├── DATA_MODEL.md
│   ├── GOVERNANCE.md
│   ├── ROADMAP.md
│   └── API_CONTRACT.md
├── examples/
│   ├── sample-law.json
│   └── sample-census.json
├── schemas/
│   ├── record.schema.json
│   └── ledger-ingest.schema.json
├── tests/
│   └── test_ledger.py
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── LICENSE
├── README.md
├── SECURITY.md
├── WHITEPAPER.md
└── ledger.py
```

## How to contribute

1. Read [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [GOVERNANCE.md](docs/GOVERNANCE.md).
2. Find a reliable source and confirm that the proposed material may lawfully be shared.
3. Preserve the source's original language and terminology when possible.
4. Record jurisdiction/community, historical period, source type, publication rights and uncertainty.
5. Submit a focused pull request with citations and tests where code or schemas change.

Start with a small, well-sourced contribution. Do not upload sensitive personal information, restricted community knowledge, credentials, or copyrighted scans/text without permission.

## iNNOVULIS™ / CIH™ integration boundary

The intended architecture places the autonomous Centralized Integration Hub (CIH™) behind a restricted gateway. Public contributors interact with documented submission and status interfaces; they do not receive access to private CIH source code, model weights, signing keys or internal policies.

The proposed CIH qualification dimensions are:

- **Structural validity:** Is the submission well-formed and internally consistent?
- **Factual correspondence:** Do the cited sources support the historical claims as represented?
- **Execution authority:** Are publication rights, permissions and applicable review approvals sufficient for the requested action?

A missing source, unresolved conflict, rights concern or unavailable verification service should result in **HOLD**, not an invented PASS. Human editorial review remains necessary. A GitHub merge, local SHA-256 hash or passing unit test is not by itself a CIH qualification or signed iReceipt™.

**Current status:** the repository contains a local ledger, tests, schemas and proposed integration documentation. A live CIH gateway, production attestation service and signed production iReceipt™ issuance are not verified or claimed.

## Documentation

- [Technical whitepaper](WHITEPAPER.md)
- [Data model and schema compatibility](docs/DATA_MODEL.md)
- [Proposed API contract](docs/API_CONTRACT.md)
- [Governance and review policy](docs/GOVERNANCE.md)
- [Roadmap and release gates](docs/ROADMAP.md)
- [Contribution guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Contribution record schema](schemas/record.schema.json)
- [Current ledger ingestion schema](schemas/ledger-ingest.schema.json)

## License and third-party material

The repository's existing [MIT License](LICENSE) remains in place for repository materials covered by it. A repository license does not automatically relicense third-party documents, scans, datasets, translations or community-held knowledge. Each contributor must identify applicable rights and permissions. See [Governance](docs/GOVERNANCE.md).

## Project principle

**Preserve the record. Preserve its source. Preserve its context. Make uncertainty visible.**


## CIH-governed knowledge infrastructure foundation

A separate reference service now provides multi-source provenance, a hierarchical jurisdiction registry, immutable record revisions, human editorial review, a protected CIH qualification boundary, Ed25519 iReceipt™ signing/verification, accepted-only search, and SQLite backup checks.

This is an executable local foundation—not a claim that a production CIH service, global gazetteer, internet-facing API, independent trust registry, or off-site replication network is deployed. See [Global Knowledge Infrastructure](docs/GLOBAL_KNOWLEDGE_INFRASTRUCTURE.md) and [API examples](docs/CIH_API_EXAMPLES.md).

Run the reference service locally:

```bash
python -m pip install -r requirements.txt
python knowledge_infrastructure.py serve --db knowledge.sqlite3 --host 127.0.0.1 --port 8080
```

Generate a development-only Ed25519 keypair with `python knowledge_infrastructure.py keygen`. Configure API tokens and the private-key path through environment secrets; never commit credentials or production signing keys. Public deployment requires TLS, hardened gateway controls, CIH identity verification, and independent key governance.
