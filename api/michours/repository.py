"""Read current (non-superseded) records into ExchangeCalendar objects."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .calendar import CoverageRange, ExchangeCalendar, Prov, Special, WeeklySchedule
from .models import Coverage, Exchange, Schedule, SpecialDay


def _prov(row) -> Prov:
    return Prov(row.__tablename__, row.source_url, row.checked_at, row.verified)


def _current(model):
    return select(model).where(model.superseded_at.is_(None))


def list_exchanges(session: Session) -> list[ExchangeCalendar]:
    rows = session.scalars(_current(Exchange).order_by(Exchange.mic)).all()
    return [load_calendar(session, r.mic, r) for r in rows]


def load_calendar(session: Session, mic: str, exchange: Exchange | None = None) -> ExchangeCalendar | None:
    ex = exchange or session.scalars(_current(Exchange).where(Exchange.mic == mic)).first()
    if ex is None:
        return None
    cal = ExchangeCalendar(ex.mic, ex.name, ex.country_code, ex.timezone, _prov(ex))
    for c in session.scalars(_current(Coverage).where(Coverage.mic == mic).order_by(Coverage.start_date)):
        cal.coverage.append(CoverageRange(c.start_date, c.end_date, _prov(c)))
    for s in session.scalars(_current(Schedule).where(Schedule.mic == mic).order_by(Schedule.effective_from)):
        cal.schedules.append(
            WeeklySchedule(s.effective_from, s.effective_to, tuple(s.weekdays), tuple(s.sessions), _prov(s))
        )
    for d in session.scalars(_current(SpecialDay).where(SpecialDay.mic == mic)):
        cal.specials[d.date] = Special(
            d.date, d.kind, d.name, tuple(d.sessions) if d.sessions is not None else None, _prov(d)
        )
    return cal
