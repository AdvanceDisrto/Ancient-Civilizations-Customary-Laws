# Data model and schema compatibility

## Two contracts, two purposes

- `schemas/record.schema.json` describes a proposed general public contribution record.
- `schemas/ledger-ingest.schema.json` describes the narrower JSON object currently accepted by `ledger.py ingest`.

Do not validate a ledger CLI payload against the contribution schema and assume it will ingest. The current Python implementation accepts only `LAW` and `CENSUS`.

## Current ledger ingestion fields

Required string fields: `jurisdiction_id`, `civilization_name`, `era`, `kind`, `title`, `text`, `source_url`, `source_license`, `as_of`.

Optional fields: `start_year`, `end_year`, `target_year`, `population`. A CENSUS requires an integer `target_year`; population may be null or a nonnegative integer. Source URL must begin with HTTPS. The implementation computes SHA-256 over UTF-8 record text.

## Current limitations

The current SQLite schema has one source URL and license string per record, does not preserve source snapshots, and does not implement record revisions, editorial states, multilingual variants or a signed receipt. Those capabilities are planned, not implemented. Historical year values may be negative for BCE records.

## Data quality principles

- Cite the exact source and a useful locator (page, section, archive identifier or stable URL).
- Record when the source was accessed or transcribed.
- Preserve original spelling and language where possible.
- Distinguish source text from translation and commentary.
- Represent uncertain dates as uncertain; do not fabricate precision.
- Distinguish a historical population estimate from an exact census count.
- Preserve conflicting accounts and explain why they differ.
- Identify publication rights separately from historical facts.
