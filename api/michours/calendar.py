"""Pure schedule logic: no database, no I/O.

All local times are converted to UTC per date with zoneinfo, so daylight-saving
changes (including weeks when the UK, EU and US clocks differ) are handled by the
IANA database, not by fixed offsets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .schemas import REGULAR, TRADING, SessionType, category

LOOKAHEAD_DAYS = 14


@dataclass(frozen=True)
class Prov:
    table: str
    source_url: str
    checked_at: datetime
    verified: bool


@dataclass(frozen=True)
class CoverageRange:
    start: date
    end: date
    prov: Prov


@dataclass(frozen=True)
class WeeklySchedule:
    effective_from: date
    effective_to: date | None
    weekdays: tuple[int, ...]
    sessions: tuple[dict, ...]
    prov: Prov

    def applies(self, d: date) -> bool:
        return self.effective_from <= d and (self.effective_to is None or d <= self.effective_to)


@dataclass(frozen=True)
class Special:
    date: date
    kind: str
    name: str
    sessions: tuple[dict, ...] | None
    prov: Prov


@dataclass
class ExchangeCalendar:
    mic: str
    name: str
    country_code: str
    timezone: str
    prov: Prov
    coverage: list[CoverageRange] = field(default_factory=list)
    schedules: list[WeeklySchedule] = field(default_factory=list)
    specials: dict[date, Special] = field(default_factory=dict)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


@dataclass(frozen=True)
class SessionUTC:
    type: str
    name: str
    category: str
    start: datetime
    end: datetime
    local_start: str
    local_end: str
    note: str | None = None


@dataclass
class Day:
    date: date
    day_type: str  # regular | early_close | modified_hours | holiday | weekend | unknown
    reason: str | None = None  # for unknown: outside_coverage | no_schedule | unverified
    name: str | None = None
    sessions: list[SessionUTC] = field(default_factory=list)
    verified: bool = False
    sources: list[Prov] = field(default_factory=list)

    @property
    def is_known(self) -> bool:
        return self.day_type != "unknown"

    def trading_blocks(self) -> list[tuple[datetime, datetime]]:
        """Merged intervals in which at least one trading session runs."""
        spans = sorted((s.start, s.end) for s in self.sessions if SessionType(s.type) in TRADING)
        blocks: list[list[datetime]] = []
        for a, b in spans:
            if blocks and a <= blocks[-1][1]:
                blocks[-1][1] = max(blocks[-1][1], b)
            else:
                blocks.append([a, b])
        return [(a, b) for a, b in blocks]


def _to_utc(d: date, hhmm: str, tz: ZoneInfo) -> datetime:
    h, m = map(int, hhmm.split(":"))
    return datetime.combine(d, time(h, m), tzinfo=tz).astimezone(UTC)


def _sessions_utc(d: date, sessions: tuple[dict, ...], tz: ZoneInfo) -> list[SessionUTC]:
    out = [
        SessionUTC(
            type=s["type"],
            name=s["name"],
            category=category(s["type"]),
            start=_to_utc(d, s["start"], tz),
            end=_to_utc(d, s["end"], tz),
            local_start=s["start"],
            local_end=s["end"],
            note=s.get("note"),
        )
        for s in sessions
    ]
    return sorted(out, key=lambda s: (s.start, s.end))


def resolve_day(cal: ExchangeCalendar, d: date, include_unverified: bool = False) -> Day:
    cov = next((c for c in cal.coverage if c.start <= d <= c.end), None)
    if cov is None:
        return Day(d, "unknown", reason="outside_coverage")
    sched = next((s for s in cal.schedules if s.applies(d)), None)
    if sched is None:
        return Day(d, "unknown", reason="no_schedule")

    used = [cal.prov, cov.prov, sched.prov]
    special = cal.specials.get(d)
    tz = cal.tz

    if special is not None and special.kind != "holiday":
        used.append(special.prov)
        day = Day(d, special.kind, name=special.name,
                  sessions=_sessions_utc(d, special.sessions or (), tz))
    elif d.isoweekday() not in sched.weekdays:
        day = Day(d, "weekend", name=special.name if special else None)
    elif special is not None:  # holiday on a scheduled weekday
        used.append(special.prov)
        day = Day(d, "holiday", name=special.name)
    else:
        day = Day(d, "regular", sessions=_sessions_utc(d, sched.sessions, tz))

    day.verified = all(p.verified for p in used)
    day.sources = used
    if not day.verified and not include_unverified:
        return Day(d, "unknown", reason="unverified", sources=used)
    return day


def days_between(cal: ExchangeCalendar, start: date, end: date, include_unverified: bool = False) -> list[Day]:
    n = (end - start).days
    return [resolve_day(cal, start + timedelta(days=i), include_unverified) for i in range(n + 1)]


@dataclass
class Status:
    at: datetime
    local_date: date
    scheduled_status: str  # open | closed | unknown
    reason: str | None
    day: Day
    active: list[SessionUTC]
    next_open: datetime | None = None
    next_close: datetime | None = None


def _next_open(cal: ExchangeCalendar, at: datetime, include_unverified: bool) -> datetime | None:
    local = at.astimezone(cal.tz).date()
    for i in range(LOOKAHEAD_DAYS + 1):
        day = resolve_day(cal, local + timedelta(days=i), include_unverified)
        if not day.is_known:
            return None  # never guess past the edge of known data
        for a, _ in day.trading_blocks():
            if a > at:
                return a
    return None


def status_at(cal: ExchangeCalendar, at: datetime, include_unverified: bool = False) -> Status:
    if at.tzinfo is None:
        raise ValueError("at must be timezone-aware")
    at = at.astimezone(UTC)
    local_date = at.astimezone(cal.tz).date()
    day = resolve_day(cal, local_date, include_unverified)

    if not day.is_known:
        return Status(at, local_date, "unknown", day.reason, day, [])

    active = [s for s in day.sessions if s.start <= at < s.end]
    if day.day_type in ("weekend", "holiday"):
        return Status(at, local_date, "closed", day.day_type, day, [],
                      next_open=_next_open(cal, at, include_unverified))

    trading = [s for s in active if SessionType(s.type) in TRADING]
    if trading:
        reason = None if any(SessionType(s.type) in REGULAR for s in trading) else "extended_hours"
        block_end = next(b for a, b in day.trading_blocks() if a <= at < b)
        # Regular, then extended, then no-trading periods, so `active[0]` is the primary session.
        rank = {"regular": 0, "extended": 1, "no_trading": 2}
        active.sort(key=lambda s: rank[s.category])
        return Status(at, local_date, "open", reason, day, active, next_close=block_end)

    types = {s.type for s in active}
    blocks = day.trading_blocks()
    if SessionType.lunch_break in types:
        reason = "lunch_break"
    elif SessionType.pre_open in types:
        reason = "pre_open"
    elif SessionType.post_close in types:
        reason = "post_close"
    elif not blocks or at < blocks[0][0]:
        reason = "before_open"
    elif at >= blocks[-1][1]:
        reason = "after_close"
    else:
        reason = "between_sessions"
    return Status(at, local_date, "closed", reason, day, active,
                  next_open=_next_open(cal, at, include_unverified))
