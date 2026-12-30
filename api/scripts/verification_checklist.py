"""Build reports/verification-checklist.md from data/*.yaml.

    uv run python scripts/verification_checklist.py

Lists every record that is still verified: false, grouped by exchange and source, so a
person can check each one and set verified: true in the YAML. Also lists what is missing.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from michours.loader import parse_file  # noqa: E402

# Things that could not be confirmed from an official source, or that rest on an assumption.
MISSING = {
    "XNAS": [
        "**All Nasdaq data.** https://www.nasdaqtrader.com/Trader.aspx?id=calendar returns a bot-check page "
        "(direct download) or an empty page (web fetch); nasdaq.com refuses the connection. Needed: 2026 market "
        "holidays and early closes, and pre-market / regular / after-hours session times. 2027 stays out unless a "
        "full official Nasdaq list is found. Save copies as described in sources/README.md.",
    ],
    "XNYS": [
        "2026 dates were read from the ICE press release with a web fetch tool (a direct download returned HTTP 403). "
        "Check the 2026 items against the release itself.",
        "Assumption to confirm: the 2026 press release lists every 2026 holiday and early close (it presents the "
        "calendar but does not say \"complete\").",
        "Assumption to confirm: on early-close days (27 Nov 2026, 24 Dec 2026, 26 Nov 2027) only the core session "
        "changes; the sources state only the 1:00 p.m. close.",
    ],
    "XLON": [
        "**2026 holidays before 24 Dec 2026.** The LSE table now starts at 24 Dec 2026, so 1 Jan to 23 Dec 2026 is "
        "outside coverage.",
    ],
    "XETR": [
        "**30 Dec 2026 (final trading session).** The circular gives phase start times (pre-trading 7:00, retail "
        "early 8:00, opening auction call 8:55, intraday auction call 13:00, closing auction call 14:00, end of "
        "post-trading 15:00) but not when continuous trading resumes after the auctions. Left out of coverage. "
        "Source: https://www.cashmarket.deutsche-boerse.com/resource/blob/5673886/22764993c4b1617c5f465186066344e6/data/Final%20trading%20session%202026.pdf",
        "**30 Dec 2027.** Deutsche Börse says different hours may apply and a circular will follow. Left out of coverage.",
        "**Regular-day pre-trading start.** Not stated on the pages read, so no pre_open session is recorded.",
        "Assumption to confirm: on 6, 17 and 27 May 2027 only late retail trading changes (ends 20:00).",
        "Assumption to confirm: session times are for DAX/TecDAX/MDAX/SDAX instruments; other segments have "
        "different auction times (see the auction schedule PDF).",
    ],
    "XTKS": [
        "**Closing auction.** The JPX Trading Hours page does not mention one, so none is recorded.",
    ],
    "All exchanges": [
        "Assumption to confirm: each schedule's effective_from is the start of its coverage. The sources describe "
        "current hours; they do not say the hours were unchanged for the whole range.",
    ],
}


def fmt_sessions(sessions) -> str:
    return "; ".join(f"{s.name} {s.start}–{s.end}" for s in sessions)


def main() -> None:
    lines = [
        "# Verification checklist",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M}Z from `data/*.yaml`. Every item below is `verified: false`.",
        "",
        "How to verify: open the source link, check the item, then set `verified: true` on that record in the "
        "YAML and run `python -m michours.loader data`. The loader writes a new version; the old one is kept. "
        "A day is only answered (not `unknown`) when the exchange, coverage, schedule and any special-day "
        "records it uses are all verified.",
        "",
        "Times are exchange-local unless marked Z.",
        "",
    ]
    total = 0
    for path in sorted((ROOT / "data").glob("*.yaml")):
        d = parse_file(path)
        lines += [f"## {d.mic}: {d.name}", ""]
        by_source: dict[str, list[str]] = defaultdict(list)
        if not d.verified:
            by_source[d.source_url].append(f"Exchange: {d.name}, time zone `{d.timezone}`, country {d.country_code}")
        for c in d.coverage:
            if not c.verified:
                by_source[c.source_url].append(
                    f"Coverage {c.start} to {c.end}: the holiday and early-close list for this range is complete"
                )
        for s in d.schedules:
            if not s.verified:
                days = ",".join(str(x) for x in s.weekdays)
                to = s.effective_to or "open-ended"
                by_source[s.source_url].append(
                    f"Regular schedule from {s.effective_from} ({to}), ISO weekdays {days}: {fmt_sessions(s.sessions)}"
                )
        for x in d.special_days:
            if not x.verified:
                desc = f"{x.date:%a %d %b %Y}: {x.kind.replace('_', ' ')}, {x.name}"
                if x.sessions:
                    desc += f" ({fmt_sessions(x.sessions)})"
                by_source[x.source_url].append(desc)
        for src, items in by_source.items():
            lines += [f"Source: <{src}>", ""]
            lines += [f"- [ ] {i}" for i in items]
            lines += [""]
            total += len(items)
        if not by_source:
            lines += ["Everything in this file is verified.", ""]
        if d.mic in MISSING:
            lines += ["**Missing or not confirmed**", ""] + [f"- {m}" for m in MISSING[d.mic]] + [""]
    lines += ["## All exchanges", ""] + [f"- {m}" for m in MISSING["All exchanges"]] + [""]
    lines[4:4] = [f"**{total} items to verify.**", ""]
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "verification-checklist.md").write_text("\n".join(lines))
    print(f"{total} items written to reports/verification-checklist.md")


if __name__ == "__main__":
    main()
