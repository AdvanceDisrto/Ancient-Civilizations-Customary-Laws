# API examples

All data below is synthetic. Inject real tokens as environment secrets; never commit them.

## Contribution

```bash
curl -X POST http://127.0.0.1:8080/v1/contributions \
  -H "Authorization: Bearer $CONTRIBUTOR_API_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: demo-submission-001" \
  -d '{
    "jurisdiction":{"name":"Synthetic polity","kind":"historical_polity","region":"Example"},
    "title":"Synthetic customary rule",
    "record_type":"custom",
    "period":"undated test fixture",
    "language":"en",
    "content":"Synthetic content; not a historical assertion.",
    "sources":[{"citation":"Synthetic source","locator":"page 1","kind":"primary","url":"https://example.org/source"}],
    "rights":{"status":"test_only","permission":"fixture"}
  }'
```

## Editorial review body

```json
{"revision":1,"reviewer":"assigned-editor","decision":"EDITORIAL_ACCEPTED","rationale":"Source and rights review completed."}
```

## CIH qualification body

```json
{"revision":1,"decision":"ACCEPTED","policy_version":"cih-policy-version","reason_codes":["SOURCE_AND_RIGHTS_QUALIFIED"],"authority_ref":"CIH-signed-decision-reference"}
```

The CIH endpoint must only be called by an authenticated CIH integration. A caller-supplied authority reference is an audit pointer, not proof of CIH identity. Production must validate a cryptographically signed CIH decision assertion.
