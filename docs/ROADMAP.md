# Roadmap

This roadmap separates current local functionality from proposed work. Items are not complete merely because they are documented.

## Phase 1 — Public foundation
- [x] Local SQLite ledger for LAW and CENSUS records.
- [x] SHA-256 text digest and duplicate suppression.
- [x] CLI ingest, search and summary.
- [x] Unit tests and GitHub Actions workflows.
- [x] Contribution, security and architecture documentation.
- [ ] Align and enforce schemas in executable validation.

## Phase 2 — Research-grade data model
- [ ] Multiple sources per record.
- [ ] Record IDs, revisions and immutable revision history.
- [ ] Translation and language relationships.
- [ ] Historical date ranges and uncertainty.
- [ ] Rights and permission review states.
- [ ] Disputed, accepted, held and superseded lifecycle.
- [ ] Database migrations and backup/restore tests.

## Phase 3 — Contributor service
- [ ] Authenticated API and scoped roles.
- [ ] Safe document ingestion and malware-resistant processing.
- [ ] Rate limiting, audit events and moderation queue.
- [ ] Public search and source citation display.
- [ ] Privacy and takedown workflow.

## Phase 4 — CIH qualification
- [ ] Public gateway threat model and API specification.
- [ ] Sandbox integration with CIH.
- [ ] Structural, factual-correspondence and authority checks.
- [ ] Explicit HOLD behavior for missing evidence or unavailable services.
- [ ] Signed decisions and policy-version binding.

## Phase 5 — Independent evidence
- [ ] Canonical receipt serialization.
- [ ] Public verification keys and key rotation/revocation.
- [ ] Independent offline verifier and test vectors.
- [ ] Tamper, replay, truncation and signature failure tests.
- [ ] Public redaction and privacy review.

## Phase 6 — Stewardship and scale
- [ ] Multilingual search and accessibility.
- [ ] Archival and academic partnerships.
- [ ] Community-specific knowledge protocols.
- [ ] Sustainable governance and review capacity.
- [ ] Public coverage and data-quality reporting.

Production status requires passing release gates and independent review. No phase should be represented as deployed until evidence exists.
