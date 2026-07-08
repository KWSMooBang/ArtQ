# External Data Integrations (EXTERNAL_INTEGRATIONS.md)

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md)

F1 (list of ongoing exhibitions/performances) data is collected in batch from public/external open APIs and normalized. Below are candidate sources and integration considerations; actual API keys/fields must be re-verified against each provider's documentation at implementation time.

> **Schedule risk:** `feat-101` (this integration) is a hard dependency for nearly every other backend feature (`feat-102` through `feat-106` in `feature_list.json`) — there is no seed/fixture data path decoupling them, by design. Since Culture Portal key approval in particular is not instant, **apply for both API keys as early as possible, ideally in parallel with `feat-001`**, rather than waiting until `feat-101` starts. Treat key acquisition as its own tracked to-do outside the feature backlog.

## Candidate Data Sources

### 1) KOPIS (Korea Performing Arts Box Office Information System)
- Scope: performance data — theater, musicals, classical music, dance, etc.
- Format: Open API (XML/JSON), provides performance list/detail/venue information
- Required work: apply for and obtain an API key, confirm request parameters (date range, region, genre codes)

### 2) Culture Portal / Ministry of Culture, Sports and Tourism public data
- Scope: exhibition and cultural-event data — museum/gallery exhibitions, etc.
- Format: Open API via the Public Data Portal (data.go.kr)
- Required work: account for approval wait time for data usage requests (not always instant), confirm the data refresh cadence

> Both sources' actual API docs must be re-checked before going into production (field names/code tables can change at the provider's discretion). This document is a design guide for "how to integrate," not a locked-in spec.

## Normalization Strategy

- Raw records from each source are converted into the common `Event` schema in `integrations/<source>/mapper.py`
- Identity key: `(source, source_id)` — the source's original ID is preserved and used as the upsert key on re-sync
- Venue matching: attempt to match existing venues by name+address similarity; create a new Venue on a mismatch (since fully automatic matching can be unreliable, consider a manual-review queue for operators)
- Status derivation: at each batch run, derive `upcoming`/`ongoing`/`ending_soon`/`ended` by comparing `start_date`/`end_date` against the current date

## Sync Batch Design

- Frequency: hourly by default, adjusted per source's API rate limits
- Stages: `fetch` → `map/normalize` → `dedupe` → `upsert` → `status refresh`
- Failure handling: isolated per source (one source's failure doesn't block other sources' sync); failures are logged and retried on the next cycle
- Observability: track last successful sync time and per-source processed counts as minimal operational metrics

## Booking Link Handling

- When a source (e.g., KOPIS) also provides a ticketing link, map it into `Event.booking_links`
- If a source doesn't provide a booking link, fall back to `source_url` (the original detail page) as the alternative link

## Items to Confirm Before Implementation

- Actual auth method for each API (key issuance process, request limits)
- Copyright/attribution requirements (e.g., whether images may be re-published)
- Region code / genre code mapping tables
