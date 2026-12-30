"""GET /v1/{mic}/status against verified test fixtures.

UTC offsets used below (2027):
  London  GMT (UTC+0) until 28 Mar, BST (UTC+1) until 31 Oct
  New York EST (UTC-5) until 14 Mar, EDT (UTC-4) until 7 Nov
  Tokyo   JST (UTC+9) all year
"""

import pytest


def status(client, mic, at, **params):
    r = client.get(f"/v1/{mic}/status", params={"at": at, **params})
    assert r.status_code == 200, r.text
    return r.json()


# ---------- response shape ----------


def test_returns_utc_and_iana_timezone(client):
    s = status(client, "XNYS", "2027-01-05T15:00:00Z")
    assert s["timezone"] == "America/New_York"
    assert s["at"] == "2027-01-05T15:00:00Z"
    assert s["local_time"] == "2027-01-05T10:00:00-05:00"
    assert s["session"]["start"].endswith("Z") and s["session"]["end"].endswith("Z")
    assert "not live trading" in s["note"]


def test_at_with_offset_is_normalised_to_utc(client):
    s = status(client, "XTKS", "2027-01-12T10:00:00+09:00")
    assert s["at"] == "2027-01-12T01:00:00Z"
    assert s["scheduled_status"] == "open"


# ---------- weekends and holidays ----------


def test_weekend_is_closed_with_reason(client):
    s = status(client, "XLON", "2027-03-13T12:00:00Z")  # Saturday
    assert s["scheduled_status"] == "closed"
    assert s["reason"] == "weekend"
    assert s["session"] is None
    assert s["next_open"] == "2027-03-15T07:50:00Z"  # Monday opening auction, still GMT


def test_holiday_is_closed_with_name(client):
    s = status(client, "XLON", "2027-03-26T10:00:00Z")
    assert s["scheduled_status"] == "closed"
    assert s["reason"] == "holiday"
    assert s["day_name"] == "Good Friday"
    # Easter Monday is also closed; the next open is Tuesday, now on BST.
    assert s["next_open"] == "2027-03-30T06:50:00Z"


def test_tokyo_holiday(client):
    s = status(client, "XTKS", "2027-01-11T01:00:00Z")
    assert (s["scheduled_status"], s["reason"], s["day_name"]) == ("closed", "holiday", "Coming of Age Day")


# ---------- early closes ----------


def test_nyse_early_close_boundaries(client):
    # 26 Nov 2027, EST: core 14:30Z-18:00Z (09:30-13:00 local)
    s = status(client, "XNYS", "2027-11-26T17:59:59Z")
    assert s["scheduled_status"] == "open"
    assert s["day_type"] == "early_close"
    assert s["next_close"] == "2027-11-26T18:00:00Z"

    s = status(client, "XNYS", "2027-11-26T18:00:00Z")
    assert (s["scheduled_status"], s["reason"], s["day_type"]) == ("closed", "after_close", "early_close")


def test_london_half_day_phases(client):
    assert status(client, "XLON", "2027-12-24T12:29:59Z")["session"]["type"] == "continuous"
    assert status(client, "XLON", "2027-12-24T12:30:00Z")["session"]["type"] == "closing_auction"
    s = status(client, "XLON", "2027-12-24T12:45:00Z")
    assert (s["scheduled_status"], s["reason"]) == ("closed", "post_close")
    s = status(client, "XLON", "2027-12-24T14:00:00Z")
    assert (s["scheduled_status"], s["reason"]) == ("closed", "after_close")


# ---------- Tokyo lunch break ----------


@pytest.mark.parametrize(
    ("at", "expected"),
    [
        ("2027-01-12T02:29:59Z", ("open", None)),  # 11:29:59 JST, morning session
        ("2027-01-12T02:30:00Z", ("closed", "lunch_break")),  # 11:30 JST
        ("2027-01-12T03:10:00Z", ("closed", "lunch_break")),  # 12:10 JST, order acceptance overlaps
        ("2027-01-12T03:30:00Z", ("open", None)),  # 12:30 JST, afternoon session
    ],
)
def test_tokyo_lunch_break(client, at, expected):
    s = status(client, "XTKS", at)
    assert (s["scheduled_status"], s["reason"]) == expected


def test_tokyo_lunch_break_next_open(client):
    s = status(client, "XTKS", "2027-01-12T03:00:00Z")
    assert s["next_open"] == "2027-01-12T03:30:00Z"
    assert {x["type"] for x in s["active_sessions"]} == {"lunch_break"}


# ---------- exact open and close boundaries ----------


@pytest.mark.parametrize(
    ("at", "status_", "reason", "session_type"),
    [
        ("2027-01-05T05:04:59Z", "closed", "before_open", None),
        ("2027-01-05T05:05:00Z", "closed", "pre_open", None),
        ("2027-01-05T07:49:59Z", "closed", "pre_open", None),
        ("2027-01-05T07:50:00Z", "open", None, "opening_auction"),
        ("2027-01-05T08:00:00Z", "open", None, "continuous"),
        ("2027-01-05T16:29:59Z", "open", None, "continuous"),
        ("2027-01-05T16:30:00Z", "open", None, "closing_auction"),
        ("2027-01-05T16:39:59Z", "open", None, "closing_price_crossing"),
        ("2027-01-05T16:40:00Z", "closed", "post_close", None),
        ("2027-01-05T17:15:00Z", "closed", "after_close", None),
    ],
)
def test_london_boundaries(client, at, status_, reason, session_type):
    s = status(client, "XLON", at)
    assert (s["scheduled_status"], s["reason"]) == (status_, reason)
    assert (s["session"] or {}).get("type") == session_type


@pytest.mark.parametrize(
    ("at", "status_", "reason", "session_type"),
    [
        ("2027-01-05T11:59:59Z", "closed", "pre_open", None),
        ("2027-01-05T12:00:00Z", "open", "extended_hours", "early_trading"),
        ("2027-01-05T14:29:59Z", "open", "extended_hours", "early_trading"),
        ("2027-01-05T14:30:00Z", "open", None, "continuous"),
        ("2027-01-05T20:59:59Z", "open", None, "continuous"),
        ("2027-01-05T21:00:00Z", "closed", "after_close", None),
    ],
)
def test_nyse_boundaries(client, at, status_, reason, session_type):
    s = status(client, "XNYS", at)
    assert (s["scheduled_status"], s["reason"]) == (status_, reason)
    assert (s["session"] or {}).get("type") == session_type


def test_next_close_spans_adjacent_sessions(client):
    # Early trading runs straight into the core session, so the next close is 16:00 ET.
    s = status(client, "XNYS", "2027-01-05T12:30:00Z")
    assert s["next_close"] == "2027-01-05T21:00:00Z"


# ---------- UK / US daylight-saving mismatch weeks ----------


def test_spring_mismatch_week(client):
    # 15 Mar 2027: New York is on EDT, London still on GMT.
    assert status(client, "XNYS", "2027-03-15T13:30:00Z")["session"]["type"] == "continuous"
    assert status(client, "XNYS", "2027-03-15T13:29:59Z")["session"]["type"] == "early_trading"
    assert status(client, "XLON", "2027-03-15T08:00:00Z")["session"]["type"] == "continuous"
    # The week before, New York was still on EST.
    assert status(client, "XNYS", "2027-03-12T13:30:00Z")["session"]["type"] == "early_trading"
    assert status(client, "XNYS", "2027-03-12T14:30:00Z")["session"]["type"] == "continuous"


def test_spring_after_both_changes(client):
    # 30 Mar 2027: London on BST, so continuous trading starts 07:00Z.
    assert status(client, "XLON", "2027-03-30T07:00:00Z")["session"]["type"] == "continuous"
    assert status(client, "XLON", "2027-03-30T06:59:59Z")["session"]["type"] == "opening_auction"


def test_autumn_mismatch_week(client):
    # 1 Nov 2027: London back on GMT, New York still on EDT.
    assert status(client, "XLON", "2027-11-01T08:00:00Z")["session"]["type"] == "continuous"
    assert status(client, "XLON", "2027-11-01T07:59:59Z")["session"]["type"] == "opening_auction"
    assert status(client, "XNYS", "2027-11-01T13:30:00Z")["session"]["type"] == "continuous"
    assert status(client, "XNYS", "2027-11-01T20:00:00Z")["reason"] == "after_close"
    # 8 Nov 2027: New York back on EST.
    assert status(client, "XNYS", "2027-11-08T13:30:00Z")["session"]["type"] == "early_trading"
    assert status(client, "XNYS", "2027-11-08T21:00:00Z")["reason"] == "after_close"


# ---------- outside coverage and unverified data ----------


@pytest.mark.parametrize("at", ["2026-06-01T10:00:00Z", "2028-01-04T10:00:00Z"])
def test_outside_coverage_is_unknown(client, at):
    s = status(client, "XLON", at)
    assert (s["scheduled_status"], s["reason"]) == ("unknown", "outside_coverage")
    assert s["session"] is None and s["next_open"] is None and s["verified"] is None


def test_next_open_never_guesses_past_coverage(client):
    # After the last half day of 2027 the next day is outside coverage.
    s = status(client, "XLON", "2027-12-31T14:00:00Z")
    assert (s["scheduled_status"], s["reason"]) == ("closed", "after_close")
    assert s["next_open"] is None


def test_unverified_record_makes_the_day_unknown(client):
    s = status(client, "XLON", "2027-08-30T10:00:00Z")
    assert (s["scheduled_status"], s["reason"]) == ("unknown", "unverified")


def test_unverified_exchange_is_unknown_by_default(client):
    s = status(client, "ZZUV", "2027-01-05T10:00:00Z")
    assert (s["scheduled_status"], s["reason"]) == ("unknown", "unverified")


def test_include_unverified_returns_flagged_draft(client):
    s = status(client, "ZZUV", "2027-01-05T10:00:00Z", include_unverified="true")
    assert s["scheduled_status"] == "open"
    assert s["verified"] is False
    s = status(client, "XLON", "2027-08-30T10:00:00Z", include_unverified="true")
    assert (s["scheduled_status"], s["reason"], s["verified"]) == ("closed", "holiday", False)


def test_verified_day_reports_sources(client):
    s = status(client, "XLON", "2027-01-05T10:00:00Z")
    assert s["verified"] is True
    assert {p["record"] for p in s["sources"]} == {"exchange", "coverage", "schedule"}
    assert all(p["source_url"].startswith("https://") for p in s["sources"])


# ---------- errors ----------


def test_unknown_mic_is_404(client):
    r = client.get("/v1/XABC/status")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "unknown_mic"
    assert "XABC" in r.json()["error"]["message"]


def test_lowercase_mic_is_accepted(client):
    assert status(client, "xlon", "2027-01-05T10:00:00Z")["mic"] == "XLON"


def test_naive_timestamp_is_rejected(client):
    r = client.get("/v1/XLON/status", params={"at": "2027-01-05T10:00:00"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_parameter"


def test_default_at_is_now(client):
    r = client.get("/v1/XLON/status")
    assert r.status_code == 200
    assert r.json()["scheduled_status"] in {"open", "closed", "unknown"}
