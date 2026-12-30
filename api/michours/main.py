"""MICHours API v1."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import repository
from .calendar import Day, ExchangeCalendar, Prov, SessionUTC, days_between, status_at
from .db import get_session

MAX_RANGE_DAYS = 366
STATUS_NOTE = (
    "scheduled_status describes the published schedule only, not live trading. "
    "Halts, outages and unannounced closures are not reflected."
)

app = FastAPI(
    title="MICHours API",
    version="1.0.0",
    description="Exchange hours, holidays and scheduled open/closed status, looked up by ISO 10383 MIC.",
)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def _error(status: int, code: str, message: str, details: Any = None) -> JSONResponse:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


@app.exception_handler(ApiError)
async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
    return _error(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {"param": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()
    ]
    return _error(422, "invalid_parameter", "One or more parameters are invalid.", details)


@app.exception_handler(StarletteHTTPException)
async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = "not_found" if exc.status_code == 404 else "http_error"
    return _error(exc.status_code, code, str(exc.detail))


# ---------- helpers ----------

DB = Annotated[Session, Depends(get_session)]
IncludeUnverified = Annotated[
    bool,
    Query(description="Return draft data that has not been verified yet, flagged with verified=false."),
]


def iso(dt: datetime | None) -> str | None:
    return None if dt is None else dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_calendar(mic: str, session: DB) -> ExchangeCalendar:
    cal = repository.load_calendar(session, mic.upper())
    if cal is None:
        raise ApiError(
            404, "unknown_mic", f"No exchange with MIC '{mic}'. See GET /v1/exchanges for supported MICs."
        )
    return cal


Cal = Annotated[ExchangeCalendar, Depends(get_calendar)]


def prov_json(p: Prov) -> dict:
    return {"record": p.table, "source_url": p.source_url, "checked_at": iso(p.checked_at), "verified": p.verified}


def session_json(s: SessionUTC) -> dict:
    out = {
        "type": s.type,
        "name": s.name,
        "category": s.category,
        "start": iso(s.start),
        "end": iso(s.end),
        "local_start": s.local_start,
        "local_end": s.local_end,
    }
    if s.note:
        out["note"] = s.note
    return out


def day_json(d: Day) -> dict:
    return {
        "date": d.date.isoformat(),
        "day_type": d.day_type,
        "reason": d.reason,
        "name": d.name,
        "sessions": [session_json(s) for s in d.sessions],
        "verified": d.verified if d.is_known else None,
        "sources": [prov_json(p) for p in d.sources],
    }


# ---------- endpoints ----------


@app.get("/v1/exchanges")
def exchanges(session: DB) -> dict:
    return {
        "exchanges": [
            {
                "mic": c.mic,
                "name": c.name,
                "country_code": c.country_code,
                "timezone": c.timezone,
                "coverage": [
                    {"start": r.start.isoformat(), "end": r.end.isoformat(), "verified": r.prov.verified}
                    for r in c.coverage
                ],
                "verified": c.prov.verified,
                "source_url": c.prov.source_url,
                "checked_at": iso(c.prov.checked_at),
            }
            for c in repository.list_exchanges(session)
        ]
    }


@app.get("/v1/{mic}/status")
def status(
    cal: Cal,
    at: Annotated[
        datetime | None,
        Query(description="ISO 8601 timestamp with offset, e.g. 2027-03-15T13:30:00Z. Defaults to now."),
    ] = None,
    include_unverified: IncludeUnverified = False,
) -> dict:
    if at is None:
        at = datetime.now(UTC)
    elif at.tzinfo is None:
        raise ApiError(422, "invalid_parameter", "at must include a UTC offset, e.g. 2027-03-15T13:30:00Z.")
    st = status_at(cal, at, include_unverified)
    return {
        "mic": cal.mic,
        "timezone": cal.timezone,
        "at": iso(st.at),
        "local_time": st.at.astimezone(cal.tz).isoformat(),
        "local_date": st.local_date.isoformat(),
        "scheduled_status": st.scheduled_status,
        "reason": st.reason,
        "day_type": st.day.day_type,
        "day_name": st.day.name,
        "session": session_json(st.active[0]) if st.scheduled_status == "open" else None,
        "active_sessions": [session_json(s) for s in st.active],
        "next_open": iso(st.next_open),
        "next_close": iso(st.next_close),
        "verified": st.day.verified if st.day.is_known else None,
        "sources": [prov_json(p) for p in st.day.sources],
        "note": STATUS_NOTE,
    }


@app.get("/v1/{mic}/hours")
def hours(
    cal: Cal,
    from_: Annotated[date, Query(alias="from", description="First exchange-local date, YYYY-MM-DD.")],
    to: Annotated[date, Query(description="Last exchange-local date (inclusive), YYYY-MM-DD.")],
    include_unverified: IncludeUnverified = False,
) -> dict:
    if to < from_:
        raise ApiError(422, "invalid_parameter", "to must be on or after from.")
    if (to - from_).days + 1 > MAX_RANGE_DAYS:
        raise ApiError(422, "invalid_parameter", f"The range may cover at most {MAX_RANGE_DAYS} days.")
    return {
        "mic": cal.mic,
        "timezone": cal.timezone,
        "from": from_.isoformat(),
        "to": to.isoformat(),
        "days": [day_json(d) for d in days_between(cal, from_, to, include_unverified)],
    }


@app.get("/v1/{mic}/holidays")
def holidays(
    cal: Cal,
    year: Annotated[int, Query(ge=1900, le=2100, description="Calendar year, e.g. 2027.")],
    include_unverified: IncludeUnverified = False,
) -> dict:
    y0, y1 = date(year, 1, 1), date(year, 12, 31)
    usable = [
        c for c in cal.coverage
        if c.start <= y1 and c.end >= y0 and (include_unverified or (c.prov.verified and cal.prov.verified))
    ]
    ranges = [(max(c.start, y0), min(c.end, y1), c) for c in usable]

    covered_days = sum((b - a).days + 1 for a, b, _ in ranges)
    year_days = (y1 - y0).days + 1
    coverage = "unknown" if covered_days == 0 else "complete" if covered_days == year_days else "partial"

    items = []
    for d in sorted(cal.specials):
        sp = cal.specials[d]
        rng = next((c for a, b, c in ranges if a <= d <= b), None)
        if rng is None:
            continue
        if not include_unverified and not sp.prov.verified:
            continue
        item = {
            "date": d.isoformat(),
            "kind": sp.kind,
            "name": sp.name,
            "verified": sp.prov.verified and rng.prov.verified and cal.prov.verified,
            "source_url": sp.prov.source_url,
            "checked_at": iso(sp.prov.checked_at),
        }
        if sp.sessions is not None:
            item["sessions"] = [
                session_json(s) for s in days_between(cal, d, d, include_unverified=True)[0].sessions
            ]
        items.append(item)

    return {
        "mic": cal.mic,
        "timezone": cal.timezone,
        "year": year,
        "coverage": coverage,
        "covered_ranges": [{"start": a.isoformat(), "end": b.isoformat()} for a, b, _ in ranges],
        "holidays": items,
    }


@app.get("/healthz", include_in_schema=False)
def healthz() -> dict:
    return {"ok": True}

