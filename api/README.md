# MICHours API v1

Exchange trading hours, holidays and scheduled open/closed status, looked up by ISO 10383 MIC.
FastAPI, Postgres, SQLAlchemy, Alembic. Everything lives in `api/`; the site at the repo root is separate.

## Run it

```sh
cd api
docker compose up --build          # Postgres on :5433, API on :8001
open http://localhost:8001/docs    # interactive docs
```

The API container runs migrations, loads `data/*.yaml`, then starts uvicorn. Set `API_PORT` to use a
different host port.

Local development without the API container:

```sh
docker compose up -d db
uv sync
uv run alembic upgrade head
uv run python -m michours.loader data
uv run uvicorn michours.main:app --reload --port 8001
```

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /v1/exchanges` | MICs, names, IANA time zones and covered date ranges |
| `GET /v1/{mic}/status?at=` | `scheduled_status` at a moment (default now). `at` needs an offset, e.g. `2027-03-15T13:30:00Z` |
| `GET /v1/{mic}/hours?from=&to=` | Sessions per exchange-local date, up to 366 days |
| `GET /v1/{mic}/holidays?year=` | Holidays, early closes and modified-hours days in a year |

All accept `include_unverified=true` to return draft data, flagged `verified: false`.

### Status

`scheduled_status` describes the published schedule, not live trading.

| scheduled_status | reason |
|---|---|
| `open` | `null` in a regular session (auction or continuous), `extended_hours` in an extended session only |
| `closed` | `weekend`, `holiday`, `before_open`, `pre_open`, `lunch_break`, `between_sessions`, `post_close`, `after_close` |
| `unknown` | `outside_coverage`, `no_schedule`, `unverified` |

`next_open` / `next_close` are UTC; `next_open` is `null` rather than guessed if the next trading day is
outside coverage or unverified.

All timestamps are UTC (`...Z`); every response includes the IANA `timezone`, and sessions include
`local_start` / `local_end`.

### Errors

```json
{"error": {"code": "unknown_mic", "message": "No exchange with MIC 'XABC'. See GET /v1/exchanges for supported MICs."}}
```

404 `unknown_mic` for an unknown MIC; 422 `invalid_parameter` for bad dates, ranges or timestamps.

## Data

One file per exchange in `data/` (`XLON`, `XNYS`, `XNAS`, `XETR`, `XTKS`), cash equities only.

- `coverage`: date ranges where the holiday and early-close list is complete. Outside them every answer is `unknown`.
- `schedules`: weekly sessions in local time, with `effective_from` / `effective_to`.
- `special_days`: `holiday`, `early_close` or `modified_hours` (with the full session list for that day).
- Session types: `opening_auction`, `continuous`, `intraday_auction`, `closing_auction`,
  `closing_price_crossing`, `trade_at_close` (regular); `early_trading`, `late_trading`, `retail_early`,
  `retail_late` (extended); `pre_open`, `post_close`, `lunch_break` (no trading).
- Every record has `source_url`, `checked_at` and `verified` (default `false`).

**Rules:** dates come only from official exchange pages or files the owner provides; anything that
cannot be confirmed is left out and listed in `reports/verification-checklist.md`. Only a person sets
`verified: true`. A day is answered only when every record it depends on (exchange, coverage, schedule,
special day) is verified.

### Verifying data

1. Work through `reports/verification-checklist.md`, checking each item against its source link.
2. Set `verified: true` on the records you checked in `data/*.yaml`.
3. Run `uv run python -m michours.loader data` (or restart the API container).
4. Regenerate the checklist: `uv run python scripts/verification_checklist.py`.

## Storage: versioned, never overwritten

Each table keeps every version of a record: `valid_from` (when loaded) and `superseded_at` (when
replaced; `null` = current). The loader inserts a new row only when a record changed, and marks the
old one superseded. Database triggers block `DELETE`, `TRUNCATE` and any `UPDATE` other than setting
`superseded_at` once. Partial unique indexes and exclusion constraints allow only one current version
per key and no overlapping current schedules or coverage ranges.

## Cross-check with exchange_calendars

```sh
uv run python scripts/compare_xcals.py     # writes reports/xcals-diff.md
```

Every difference in trading days, open, close and lunch break for 2026-2027 is reported. Nothing is
changed automatically.

## Tests

```sh
docker compose up -d db
uv run pytest
```

Tests use the `michours_test` database and their own fixtures in `tests/fixtures` (marked verified for
testing only). They cover weekends, holidays, early closes, Tokyo's lunch break, exact open and close
boundaries, the UK/US daylight-saving mismatch weeks, dates outside coverage, unverified data, errors,
and the append-only storage rules.
