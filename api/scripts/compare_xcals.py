"""Compare data/*.yaml with the exchange_calendars library, 2026-2027.

    uv run python scripts/compare_xcals.py            # writes reports/xcals-diff.md

Reports every difference. Nothing is changed automatically: the report is for a person to
review against the exchange's own sources.

Compared per date:
- trading day or not
- open   = start of the first `continuous` session (exchange_calendars' "open")
- close  = end of the last `continuous` session (exchange_calendars' "close")
- break  = the `lunch_break` session, if any
Unverified records are included (this is a data check, not an API answer).
Dates outside our coverage are counted but not compared.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import exchange_calendars as xcals
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from michours.calendar import (  # noqa: E402
    CoverageRange,
    ExchangeCalendar,
    Prov,
    Special,
    WeeklySchedule,
    resolve_day,
)
from michours.loader import parse_file  # noqa: E402

START, END = date(2026, 1, 1), date(2027, 12, 31)


def calendar_from_yaml(path: Path) -> ExchangeCalendar:
    d = parse_file(path)

    def prov(m, table):
        return Prov(table, m.source_url, m.checked_at, m.verified)

    def sess(ss):
        return tuple(s.model_dump(mode="json", exclude_none=True) for s in ss)

    cal = ExchangeCalendar(d.mic, d.name, d.country_code, d.timezone, prov(d, "exchange"))
    cal.coverage = [CoverageRange(c.start, c.end, prov(c, "coverage")) for c in d.coverage]
    cal.schedules = [
        WeeklySchedule(s.effective_from, s.effective_to, tuple(s.weekdays), sess(s.sessions), prov(s, "schedule"))
        for s in d.schedules
    ]
    cal.specials = {
        x.date: Special(x.date, x.kind, x.name, sess(x.sessions) if x.sessions else None, prov(x, "special_day"))
        for x in d.special_days
    }
    return cal


def fmt(ts, tz) -> str:
    if ts is None:
        return "—"
    return f"{ts.astimezone(tz):%H:%M} local ({ts.astimezone(UTC):%H:%MZ})"


def ours_for(cal: ExchangeCalendar, d: date):
    day = resolve_day(cal, d, include_unverified=True)
    if not day.is_known:
        return None
    cont = [s for s in day.sessions if s.type == "continuous"]
    brk = next((s for s in day.sessions if s.type == "lunch_break"), None)
    return {
        "trading": bool(cont),
        "open": cont[0].start if cont else None,
        "close": cont[-1].end if cont else None,
        "break_start": brk.start if brk else None,
        "break_end": brk.end if brk else None,
        "label": day.name or day.day_type,
    }


def theirs_for(xc, d: date):
    ts = pd.Timestamp(d)
    if not xc.is_session(ts):
        return {"trading": False, "open": None, "close": None, "break_start": None, "break_end": None}
    row = xc.schedule.loc[ts]

    def py(v):
        return None if pd.isna(v) else v.to_pydatetime().astimezone(UTC)

    return {
        "trading": True,
        "open": py(row["open"]),
        "close": py(row["close"]),
        "break_start": py(row["break_start"]),
        "break_end": py(row["break_end"]),
    }


def compare(path: Path):
    cal = calendar_from_yaml(path)
    mic = cal.mic
    xc = xcals.get_calendar(mic, start="2025-12-01", end="2028-01-31")
    tz = cal.tz
    diffs: list[tuple[date, str, str, str, str]] = []
    skipped = 0
    gaps: list[list[date]] = []
    compared = 0
    d = START
    while d <= END:
        ours = ours_for(cal, d)
        if ours is None:
            skipped += 1
            if gaps and gaps[-1][1] == d - timedelta(days=1):
                gaps[-1][1] = d
            else:
                gaps.append([d, d])
        else:
            compared += 1
            theirs = theirs_for(xc, d)
            if ours["trading"] != theirs["trading"]:
                diffs.append((d, "trading day", "open" if ours["trading"] else f"closed ({ours['label']})",
                              "open" if theirs["trading"] else "closed", ""))
            elif ours["trading"]:
                for f in ("open", "close", "break_start", "break_end"):
                    if ours[f] != theirs[f]:
                        diffs.append((d, f, fmt(ours[f], tz), fmt(theirs[f], tz), ours["label"]))
        d += timedelta(days=1)
    return mic, type(xc).__name__, compared, skipped, diffs, gaps


def summarise(diffs):
    """Group repeated identical differences (same field, ours, theirs) for readability."""
    groups = defaultdict(list)
    for d, f, o, t, label in diffs:
        groups[(f, o, t)].append((d, label))
    return groups


def main() -> None:
    out = [
        "# Differences: MICHours data vs exchange_calendars",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M}Z with exchange_calendars {xcals.__version__}. "
        f"Range {START} to {END}.",
        "",
        "Nothing here has been resolved. For each difference, check the exchange's own source and "
        "correct the YAML if ours is wrong.",
        "",
        "Fields: `open` = start of the first continuous session, `close` = end of the last continuous "
        "session, `break_*` = lunch break. Dates outside our coverage are not compared.",
        "",
        "exchange_calendars does not model auctions, pre-open, extended-hours or retail sessions, so "
        "those are not compared. It is a cross-check, not an official source.",
        "",
    ]
    total = 0
    for path in sorted((ROOT / "data").glob("*.yaml")):
        mic, xname, compared, skipped, diffs, gaps = compare(path)
        total += len(diffs)
        result = "**NOT COMPARED**: no dates in our coverage." if compared == 0 else f"**{len(diffs)} differences.**"
        out += [f"## {mic}", "",
                f"exchange_calendars class: `{xname}`. Compared {compared} dates; "
                f"{skipped} dates outside our coverage were not compared. {result}", ""]
        if xname != f"{mic}ExchangeCalendar":
            out += [f"Note: exchange_calendars has no separate {mic} calendar; it maps {mic} to `{xname}`.", ""]
        if gaps:
            out += ["Not compared (outside our coverage): "
                    + ", ".join(f"{a}" if a == b else f"{a} to {b}" for a, b in gaps) + ".", ""]
        if compared == 0:
            continue
        if not diffs:
            out += ["No differences.", ""]
            continue
        groups = summarise(diffs)
        out += ["| Field | Ours | exchange_calendars | Dates |", "|---|---|---|---|"]
        for (f, o, t), items in sorted(groups.items(), key=lambda kv: kv[1][0][0]):
            dates = ", ".join(f"{d:%Y-%m-%d} ({label})" if label else f"{d:%Y-%m-%d}" for d, label in items)
            if len(items) > 12:
                dates = f"{len(items)} dates, {items[0][0]} to {items[-1][0]}"
            out += [f"| {f} | {o} | {t} | {dates} |"]
        out += [""]
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "xcals-diff.md").write_text("\n".join(out))
    print(f"{total} differences written to reports/xcals-diff.md")


if __name__ == "__main__":
    main()
