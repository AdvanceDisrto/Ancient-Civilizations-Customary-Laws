# Proposed public API contract

**Status: design only. No live endpoint is currently deployed or verified.**

## Principles
The public API is a narrow boundary between contributor-facing applications and private CIH™ services. It must never expose internal CIH source, policy internals, private model weights, signing keys or unrestricted administrative operations.

## Proposed endpoints

### POST /v1/contributions
Accepts a bounded contribution document, its canonical digest, source references, rights declaration and an idempotency key. Requires authenticated, scoped contributor authorization. Returns a submission identifier and initial state such as SUBMITTED or HOLD.

### GET /v1/contributions/{id}
Returns only public-safe metadata: identifier, revision, state, timestamps, reason codes and links to public source material.

### GET /v1/receipts/{id}
Returns a redacted signed receipt only if one was actually issued. If no receipt exists, return a clear not-found or not-issued response; never synthesize one.

## Required controls
TLS; authentication and authorization for writes; least privilege; request size limits; rate limiting; idempotency and replay defense; strict schema validation; safe URL handling; audit logging; privacy review; key rotation and revocation; and explicit error semantics.

## Failure behavior
Unavailable CIH, missing source evidence, unresolved rights or failed signature verification must produce HOLD or a typed failure. Do not downgrade a verification failure to acceptance. Do not treat HTTP success as evidence that a payment, legal action or historical claim is valid.

## Example response (illustrative only)
```json
{
  "submission_id": "example-submission-001",
  "state": "HOLD",
  "reason_codes": ["CIH_NOT_CONNECTED", "HUMAN_REVIEW_REQUIRED"],
  "receipt": null
}
```
