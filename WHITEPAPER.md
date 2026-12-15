# Ancient Civilizations & Customary Laws
## Open historical knowledge and evidence qualification
**Technical whitepaper · Version 0.2 · Status: architecture and local foundation**

## Abstract

Ancient Civilizations & Customary Laws is a public, community-oriented effort to organize historical legal, customary, regulatory and demographic source material. The project combines structured records, explicit provenance, rights metadata, local integrity checks, editorial review and a proposed controlled integration with the autonomous iNNOVULIS™ Centralized Integration Hub (CIH™).

The project does not claim complete global coverage, automated historical truth, legal authority or a live CIH integration. Its present executable foundation is a local Python/SQLite ledger supporting LAW and CENSUS records, SHA-256 text digests, duplicate suppression, search, summaries and unit tests.

## 1. Problem and objectives

Historical material is dispersed across archives, publications, repositories, languages and community knowledge systems. The same event or practice may be described differently by different sources. A useful research system must therefore preserve source context and uncertainty rather than collapse disagreement into one asserted answer.

Objectives:
1. Represent records with stable identifiers and revisions.
2. Preserve citations, source locators, rights and provenance.
3. Distinguish primary sources, secondary scholarship, oral testimony and interpretation.
4. Preserve original language and identify translations.
5. Represent dates and historical periods with uncertainty.
6. Maintain a correction and supersession history.
7. Provide open contribution pathways without exposing private infrastructure.
8. Make machine checks and human review results distinguishable.

## 2. Scope and non-goals

### In scope
Historical laws and legal texts; customary practices; community rules; historical administrative records; census and demographic records; translations; scholarly interpretations; source metadata; provenance and review history.

### Out of scope
Current legal advice; authoritative statements of present-day law; adjudication of legal disputes; unrestricted publication of private or sacred knowledge; automatic determination of historical truth; claims that every civilization or record has been collected.

## 3. Record model

A record should include:
- Stable record ID and revision.
- Title and record type.
- Jurisdiction, civilization, community or cultural context.
- Historical period, date expression and uncertainty.
- Original language and translation metadata.
- One or more sources with citations, locators and source classification.
- Rights, license, permission and attribution information.
- Contributor and reviewer attribution where appropriate and consented.
- Review state, decision reason and related/superseding records.
- Content digest and timestamps for integrity and audit purposes.

See [docs/DATA_MODEL.md](docs/DATA_MODEL.md). The contribution schema and current executable ledger ingestion schema are separate contracts; they must not be treated as interchangeable.

## 4. Existing implementation

`ledger.py` currently implements a dependency-free SQLite ledger:
- `jurisdictions` table for name and era metadata.
- `records` table with LAW/CENSUS kind, title, text, source URL, source license, as-of date, optional census year/population and SHA-256 text digest.
- HTTPS-only source URL validation.
- Basic required-field and census-value validation.
- Unique constraint on jurisdiction, type, source URL and text digest.
- `INSERT OR IGNORE` duplicate suppression.
- Search by title or text and counts by record type.
- CLI commands for ingest, search and summary.

Current limitations include substring rather than full-text search, a narrow LAW/CENSUS type set, no multi-source relational table, no versioned event log, no web service, no authentication, no production signature service and no live CIH call. The current code must be extended and migrated deliberately before claiming the broader model is implemented.

## 5. Proposed architecture

### Public contribution plane
GitHub issues and pull requests provide the initial public contribution mechanism. A future web interface may submit validated records through a restricted gateway. Submissions are untrusted data and must be size-limited, sanitized and reviewed.

### Data and provenance plane
A canonical record representation binds content to source manifests, rights statements, revision and status. Content digests detect byte changes; they do not prove that a source is authentic or that an interpretation is true.

### CIH qualification plane
The autonomous CIH™ coordinates qualification and enforcement. Internal VPU™ and other verification mechanisms are mechanisms within the CIH, not separate governing authorities. Public systems call only a narrow, authenticated API. Private policies, keys, models and internal source remain private.

### Human editorial plane
Maintainers and subject-matter reviewers assess source quality, context, translation, rights and contested interpretations. AI tools may assist discovery or translation, but generated material must be labeled and must not be treated as a primary source.

### Evidence plane
A future iReceipt™ may bind the canonical record digest, source manifest digest, policy version, decision, reason codes, signer identity, timestamp and predecessor receipt. It must be signed by a controlled key and independently verifiable. A local hash or Git commit is not a signed iReceipt™.

## 6. Qualification lifecycle

`SUBMITTED → SCHEMA_CHECK → SOURCE_REVIEW → RIGHTS_REVIEW → CIH_QUALIFICATION → HUMAN_REVIEW → ACCEPTED | HOLD | REJECTED`

- **ACCEPTED:** the record passed the declared review gates for the stated purpose.
- **HOLD:** evidence, rights, authority, reviewer availability or service state is incomplete or disputed.
- **REJECTED:** the submission fails a documented requirement; a reason is recorded.
- **DISPUTED:** credible conflicting evidence or interpretation is recorded.
- **SUPERSEDED:** a later revision replaces the record for current presentation while history remains traceable.

A repository merge does not automatically set a record to ACCEPTED. Missing or conflicting evidence must not be converted into PASS by default.

## 7. Proposed public API contract

See [docs/API_CONTRACT.md](docs/API_CONTRACT.md). The initial proposal covers:
- `POST /v1/contributions` — submit a bounded record and idempotency key.
- `GET /v1/contributions/{id}` — retrieve status and reason codes.
- `GET /v1/receipts/{id}` — retrieve a public/redacted receipt if one exists.

These are design contracts only; no operational endpoint is asserted. Require TLS, scoped authentication for write operations, rate limits, request-size limits, replay protection, audit logs and explicit privacy controls.

## 8. Integrity, signatures and receipts

A production evidence envelope should define canonical serialization, digest algorithm, signature algorithm, key identifiers, trust roots, key rotation, revocation, timestamp semantics, receipt chaining and verification behavior. Verification must distinguish:
- Content integrity.
- Signature validity.
- Signer authorization.
- Source authenticity.
- Factual support.
- Editorial acceptance.
- Legal publication authority.

These are separate claims. A valid signature proves that a key signed bytes; it does not prove the historical proposition is true.

## 9. Security and privacy

Treat source files, PDFs, URLs, metadata and user submissions as hostile input. Isolate parsers; prevent path traversal, SSRF and unsafe deserialization; sanitize HTML; avoid executing contributed code; use least-privilege credentials; protect CI secrets; and publish only material with appropriate rights.

Do not publish sensitive personal information, private records, restricted cultural knowledge or materials whose publication is not authorized. Provide a private vulnerability reporting channel and a correction/removal process. Public forks may persist after removal from the canonical repository.

## 10. Governance

The project welcomes worldwide contributions while recognizing that communities may have their own protocols for access, attribution, sacred knowledge and culturally sensitive material. Contributors should not be pressured to disclose private identity. Review decisions should be reasoned, transparent and appealable. Rights to source material must be assessed separately from the MIT license covering repository code and original contributions.

See [docs/GOVERNANCE.md](docs/GOVERNANCE.md).

## 11. Verification and release gates

Required test areas:
- Schema validation and malformed input.
- Missing/invalid source metadata.
- HTTPS enforcement.
- Duplicate and retry behavior.
- Census year and population boundaries.
- Content tampering and digest mismatch.
- Conflicting and superseded records.
- Rights and permission holds.
- Redaction and privacy.
- Gateway timeout, replay and signature failure.
- Independent receipt verification.

The existing unit tests cover a subset of local ledger behavior. Production release requires broader tests, independent review, operational monitoring, backup/restore validation, threat modeling and a verified CIH integration. No test result should be described as broader than its actual scope.

## 12. Roadmap

1. **Foundation:** document current behavior, schemas, local tests and contribution policy.
2. **Data model:** align contribution and ingestion schemas; add migrations and richer provenance.
3. **Research workflow:** source cataloguing, review states, translations and disputes.
4. **Service layer:** authenticated API, authorization, rate limits and audit events.
5. **CIH integration:** sandbox qualification, signed decisions and failure-closed behavior.
6. **Independent verification:** public receipt format, key registry, verifier and test vectors.
7. **Scale and stewardship:** multilingual search, community partnerships, archival preservation and governance review.

## 13. Limitations and disclaimer

This is an evolving research infrastructure project. It is not a legal authority, legal advice service, official census source or guarantee of completeness. Historical sources may be incomplete, biased, mistranslated, disputed or unavailable. Users must consult qualified professionals and authoritative current sources for present-day legal questions.
