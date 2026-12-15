# Ancient Civilizations & Customary Laws
## Open historical knowledge and evidence qualification — v0.1
**Status:** Proposed architecture; live CIH integration not verified.

### 1. Mission
Build a multilingual, globally accessible repository of historical laws, customary practices, rules and census records across civilizations, jurisdictions and eras. Completeness is an aspiration, not an achieved claim. Preserve original texts, translations, historical context and competing interpretations.

### 2. Knowledge model
Each record has a stable identifier, revision, title, jurisdiction or community, historical period (including uncertainty), language, record type, source citations, rights statement, contributor attribution where consented, and review status. Distinguish primary evidence, secondary scholarship, oral testimony and interpretation. Distinguish historical practice from current enforceable law. Never infer universal agreement from a single source. Preserve conflicting accounts as separate linked records.

### 3. Architecture
Public contributors submit records through GitHub pull requests. A proposed public CIH gateway accepts bounded, authenticated submissions and returns a qualification status. The autonomous Centralized Integration Hub (CIH™) remains private and governs qualification, coordination and enforcement; its internal verification mechanisms assess structural validity, factual correspondence to cited evidence, and execution authority. Buddy™ may assist with discovery, translation and explanation; AI-generated content is labeled and reviewed. i™ provides the intended operating environment, iTHREAD™ the intended continuity layer, and iReceipt™ the intended evidence envelope. None of these integrations is asserted deployed here.

### 4. Qualification lifecycle
SUBMITTED → SCHEMA_CHECK → SOURCE_REVIEW → RIGHTS_REVIEW → CIH_QUALIFICATION → HUMAN_REVIEW → ACCEPTED or HOLD/REJECT. Missing evidence, conflicting evidence or unavailable CIH results in HOLD for qualification. Rejection records a reason and permits correction. Human maintainers retain editorial responsibility. A GitHub merge is not a CIH verification receipt. An accepted record can be superseded or disputed without erasing its history, subject to lawful removal and privacy obligations.

### 5. Public interface contract (proposed)
POST /v1/contributions submits record ID, revision, canonical content digest, source references and idempotency key. GET /v1/contributions/{id} returns status and reason codes. GET /v1/receipts/{id} returns a public, redacted receipt if issued. Require TLS, scoped authentication for writes, size limits, rate limits, replay protection and explicit consent for personal information. No endpoint is currently specified as operational. Never place private credentials, model weights, private CIH source or signing keys in the public repository.

### 6. Evidence and receipts
A future iReceipt should bind record digest, source manifest digest, policy version, qualification decision, reason codes, timestamp, predecessor receipt and signer identity. Use a documented canonical serialization and SHA-256 digest, authenticated signatures and published verification keys with rotation and revocation. Hashes prove integrity of bytes, not truth of historical claims. Independent reviewers must assess sources and context. No unsigned fixture may be presented as a certified receipt.

### 7. Security and privacy
Treat all submissions and cited documents as untrusted data, never executable instructions. Isolate parsers, restrict outbound requests, prevent SSRF and path traversal, sanitize rendered content, and avoid automatic execution of contributor code. Do not publish sensitive personal information, sacred or restricted cultural knowledge without appropriate permission, or copyrighted materials without authorization. Provide correction, removal and security reporting channels. Public forks may retain previously published content.

### 8. Governance and rights
The existing MIT license applies to repository materials to the extent contributors have rights to license them. Third-party records retain their own terms; citation alone does not grant redistribution rights. Respect community protocols and attribution. Maintainers review submissions transparently and disclose conflicts of interest. No contributor is required to disclose private identity. Public access is not access to private infrastructure. MIT-licensed materials may be used independently; CIH qualification is a condition of an official verification claim, not a new restriction on MIT rights.

### 9. Evaluation and deployment gates
Test schema validity, duplicate and replay handling, altered source digests, conflicting evidence, missing permissions, gateway outage, signature tampering, redaction and independent verification. Publish test results with environment and limitations. Pilot with a small reviewed corpus before expanding. Production qualification remains HOLD until the gateway, trust roots, policies, independent verifier and operational review are demonstrated.

### 10. Scope limitations
This project is historical and educational, not legal advice or an official legal authority. Coverage, translation quality and source availability vary. No claim of complete global coverage, automated historical truth, or live CIH certification is made.
