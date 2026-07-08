# ArtQ Backend Data Model

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md)

Based on PostgreSQL + PostGIS. Types are conceptual and can be adjusted during actual migration.

## Venue

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| name | text | Venue name |
| address | text | Address (lot number or road name) |
| region | text | Province/city level, used for filtering |
| lat / lng | double | Coordinates (for display) |
| geom | geography(Point, 4326) | PostGIS geospatial index |
| category | text | museum / gallery / theater / hall, etc. |
| created_at / updated_at | timestamptz | |

## Event (Exhibition/Performance)

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| type | enum(exhibition, performance) | Category used for the F1 filter |
| title | text | |
| description | text | |
| venue_id | FK → Venue | |
| start_date / end_date | date | Duration |
| status | enum(upcoming, ongoing, ending_soon, ended) | Can be derived at query time, but kept updated via batch for filter performance |
| price_info | text / jsonb | Pricing info (free/paid, tiered pricing, etc.) |
| images | jsonb (array of url) | URLs point directly at the source's own hosting — v1 does not download/re-host into S3 (see note below) |
| source | text | Data source (e.g., `kopis`, `culture_portal`) |
| source_id | text | Original ID from the source |
| source_url | text | URL of the original detail page (required for source attribution) |
| booking_links | jsonb (array of {provider, url}) | F2 booking deep links |
| created_at / updated_at | timestamptz | |

- Unique constraint: `(source, source_id)` — used as the upsert/dedup key during sync
- Indexes: `venue_id`, `status`, `type`, `(start_date, end_date)`
- Geospatial queries join through `Venue.geom` (coordinates are not duplicated on Event itself)
- **Image hosting decision (v1):** `images` stores the source's original URLs directly; the app does not download and re-host them to S3/CloudFront. This is simpler to ship but accepts the risk that a source can break or remove an image at any time (hotlink dependency). Revisit if broken images become a noticeable problem — the fix is additive (a background job that mirrors `images` into S3 and rewrites the field), not a schema change

## Curation (Curated Collection)

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| title | text | |
| description | text | |
| cover_image | text (url) | |
| published_at | timestamptz nullable | null means draft |
| created_at / updated_at | timestamptz | |

## CurationItem (Curation ↔ Event mapping)

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| curation_id | FK → Curation | |
| event_id | FK → Event | |
| order | int | Display order |
| note | text nullable | Curator's comment |

## DailyPick (Today's Pick, F6)

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| pick_date | date | unique — one entry per day |
| pick_type | enum(artwork, artist, event) | |
| event_id | FK → Event, nullable | referenced when pick_type=event |
| title | text | own content title when pick_type is artwork/artist |
| description | text | |
| image | text (url) | |
| created_at | timestamptz | |

## AIQueryLog (F5 query log)

| Column | Type | Description |
|---|---|---|
| id | UUID / PK | |
| session_id | text nullable | client session identifier (anonymous basis) |
| query_type | enum(text, image) | |
| input_text | text nullable | |
| input_image_ref | text nullable | storage path/URL of the uploaded image |
| related_event_id | FK → Event, nullable | |
| response_text | text | |
| provider | text | identifier of the AI provider actually used (`mock` while undecided) |
| created_at | timestamptz | |

## Relationship Summary

- `Venue 1 --- N Event`
- `Event 1 --- N CurationItem N --- 1 Curation`
- `Event 1 --- N AIQueryLog` (nullable, a query may not be about a specific event)
- `DailyPick` optionally references an `Event` (standalone artwork/artist content is also possible)

## Future Extensions (out of v1 scope)

- `User`, `Favorite` — add once login/personalization is introduced
- `Curation.created_by` — add once operator accounts are introduced
