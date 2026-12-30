"""Load data/*.yaml into the versioned tables.

    python -m michours.loader data/

For each record the loader compares the YAML with the current row (same logical key).
- Unchanged: nothing is written.
- Changed: a new row is inserted and the old row gets superseded_at.
- Removed from the YAML: the current row gets superseded_at.
Rows are never updated in place or deleted. The `verified` flag is copied from the
YAML exactly as written; the loader never sets it.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Coverage, Exchange, Schedule, SpecialDay
from .schemas import ExchangeFile

PROVENANCE = ("source_url", "checked_at", "verified", "note")


@dataclass
class LoadReport:
    inserted: dict[str, int] = field(default_factory=dict)
    superseded: dict[str, int] = field(default_factory=dict)
    unchanged: dict[str, int] = field(default_factory=dict)

    def bump(self, kind: str, table: str) -> None:
        d = getattr(self, kind)
        d[table] = d.get(table, 0) + 1

    def __str__(self) -> str:
        tables = sorted({*self.inserted, *self.superseded, *self.unchanged})
        return "\n".join(
            f"  {t:<12} inserted={self.inserted.get(t, 0):<4} superseded={self.superseded.get(t, 0):<4}"
            f" unchanged={self.unchanged.get(t, 0)}"
            for t in tables
        )


def parse_file(path: Path) -> ExchangeFile:
    with path.open() as f:
        raw = yaml.safe_load(f)
    data = ExchangeFile.model_validate(raw)
    if path.stem.upper() != data.mic:
        raise ValueError(f"{path.name}: file name must match mic {data.mic}")
    return data


def _prov(m: Any) -> dict[str, Any]:
    return {k: getattr(m, k) for k in PROVENANCE}


def _sessions(sessions: list | None) -> list[dict] | None:
    if sessions is None:
        return None
    return [s.model_dump(mode="json", exclude_none=True) for s in sessions]


def _same(row: Any, values: dict[str, Any]) -> bool:
    for k, v in values.items():
        cur = getattr(row, k)
        if isinstance(v, datetime) and isinstance(cur, datetime):
            if cur.astimezone(UTC) != v.astimezone(UTC):
                return False
        elif cur != v:
            return False
    return True


def _sync(
    session: Session,
    model: type,
    current: dict[Any, Any],
    desired: dict[Any, dict[str, Any]],
    now: datetime,
    report: LoadReport,
) -> None:
    table = model.__tablename__
    # Retire removed keys first, so a corrected date range cannot collide with the
    # overlap constraint of the row it replaces.
    for key, row in current.items():
        if key not in desired:
            row.superseded_at = now
            report.bump("superseded", table)
    session.flush()
    for key, values in desired.items():
        row = current.get(key)
        if row is not None and _same(row, values):
            report.bump("unchanged", table)
            continue
        if row is not None:
            row.superseded_at = now
            session.flush()  # free the "current" unique slot before inserting
            report.bump("superseded", table)
        session.add(model(**values, valid_from=now))
        report.bump("inserted", table)
    session.flush()


def load_exchange(session: Session, data: ExchangeFile, report: LoadReport, now: datetime) -> None:
    mic = data.mic

    def cur(model: type, key) -> dict:
        rows = session.scalars(
            select(model).where(model.mic == mic, model.superseded_at.is_(None))
        ).all()
        return {key(r): r for r in rows}

    _sync(
        session, Exchange, cur(Exchange, lambda r: r.mic),
        {mic: {"mic": mic, "name": data.name, "country_code": data.country_code,
               "timezone": data.timezone, **_prov(data)}},
        now, report,
    )
    _sync(
        session, Coverage, cur(Coverage, lambda r: (r.start_date, r.end_date)),
        {(c.start, c.end): {"mic": mic, "start_date": c.start, "end_date": c.end, **_prov(c)}
         for c in data.coverage},
        now, report,
    )
    _sync(
        session, Schedule, cur(Schedule, lambda r: (r.effective_from, r.effective_to)),
        {(s.effective_from, s.effective_to): {
            "mic": mic, "effective_from": s.effective_from, "effective_to": s.effective_to,
            "weekdays": s.weekdays, "sessions": _sessions(s.sessions), **_prov(s)}
         for s in data.schedules},
        now, report,
    )
    _sync(
        session, SpecialDay, cur(SpecialDay, lambda r: r.date),
        {d.date: {"mic": mic, "date": d.date, "kind": d.kind, "name": d.name,
                  "sessions": _sessions(d.sessions), **_prov(d)}
         for d in data.special_days},
        now, report,
    )


def load_dir(session: Session, directory: Path, now: datetime | None = None) -> LoadReport:
    now = now or datetime.now(UTC)
    report = LoadReport()
    files = sorted(directory.glob("*.yaml"))
    if not files:
        raise SystemExit(f"no .yaml files in {directory}")
    parsed = [parse_file(p) for p in files]  # validate everything before writing anything
    for data in parsed:
        load_exchange(session, data, report, now)
    return report


def main(argv: list[str]) -> None:
    from .db import SessionLocal

    directory = Path(argv[1] if len(argv) > 1 else "data")
    with SessionLocal.begin() as session:
        report = load_dir(session, directory)
    print(f"Loaded {directory}:\n{report}")


if __name__ == "__main__":
    main(sys.argv)
