"""GET /v1/exchanges, /v1/{mic}/hours and /v1/{mic}/holidays."""


def hours(client, mic, start, end, **params):
    r = client.get(f"/v1/{mic}/hours", params={"from": start, "to": end, **params})
    assert r.status_code == 200, r.text
    return r.json()


def by_type(day, t):
    return [s for s in day["sessions"] if s["type"] == t]


def test_exchanges_lists_all(client):
    r = client.get("/v1/exchanges")
    assert r.status_code == 200
    ex = {e["mic"]: e for e in r.json()["exchanges"]}
    assert set(ex) == {"XLON", "XNYS", "XTKS", "ZZUV"}
    assert ex["XTKS"]["timezone"] == "Asia/Tokyo"
    assert ex["XLON"]["coverage"] == [{"start": "2027-01-01", "end": "2027-12-31", "verified": True}]


def test_hours_day_types(client):
    days = hours(client, "XLON", "2027-03-25", "2027-03-30")["days"]
    assert [d["day_type"] for d in days] == [
        "regular", "holiday", "weekend", "weekend", "holiday", "regular",
    ]
    assert days[1]["name"] == "Good Friday"
    assert days[2]["sessions"] == []


def test_hours_utc_across_uk_dst_change(client):
    days = hours(client, "XLON", "2027-03-25", "2027-03-30")["days"]
    assert by_type(days[0], "continuous")[0]["start"] == "2027-03-25T08:00:00Z"  # GMT
    assert by_type(days[5], "continuous")[0]["start"] == "2027-03-30T07:00:00Z"  # BST
    assert by_type(days[5], "continuous")[0]["local_start"] == "08:00"


def test_hours_us_dst_mismatch(client):
    d = hours(client, "XNYS", "2027-03-15", "2027-03-15")["days"][0]
    core = by_type(d, "continuous")[0]
    assert (core["start"], core["end"]) == ("2027-03-15T13:30:00Z", "2027-03-15T20:00:00Z")


def test_hours_tokyo_lunch_break(client):
    d = hours(client, "XTKS", "2027-01-12", "2027-01-12")["days"][0]
    lunch = by_type(d, "lunch_break")[0]
    assert (lunch["start"], lunch["end"]) == ("2027-01-12T02:30:00Z", "2027-01-12T03:30:00Z")
    assert lunch["category"] == "no_trading"
    assert [s["start"] for s in by_type(d, "continuous")] == ["2027-01-12T00:00:00Z", "2027-01-12T03:30:00Z"]


def test_hours_early_close(client):
    d = hours(client, "XNYS", "2027-11-26", "2027-11-26")["days"][0]
    assert d["day_type"] == "early_close"
    assert by_type(d, "continuous")[0]["end"] == "2027-11-26T18:00:00Z"


def test_hours_outside_coverage_and_unverified(client):
    days = hours(client, "XLON", "2027-12-31", "2028-01-01")["days"]
    assert days[0]["day_type"] == "early_close"
    assert (days[1]["day_type"], days[1]["reason"]) == ("unknown", "outside_coverage")
    d = hours(client, "XLON", "2027-08-30", "2027-08-30")["days"][0]
    assert (d["day_type"], d["reason"], d["sessions"]) == ("unknown", "unverified", [])


def test_hours_validation(client):
    r = client.get("/v1/XLON/hours", params={"from": "2027-02-01", "to": "2027-01-01"})
    assert r.status_code == 422
    r = client.get("/v1/XLON/hours", params={"from": "2027-01-01", "to": "2028-01-02"})
    assert r.status_code == 422
    r = client.get("/v1/XLON/hours", params={"from": "2027-01-01"})
    assert r.status_code == 422 and r.json()["error"]["details"][0]["param"] == "to"


def test_hours_unknown_mic(client):
    r = client.get("/v1/NOPE/hours", params={"from": "2027-01-01", "to": "2027-01-02"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "unknown_mic"


def test_holidays_complete_year(client):
    h = client.get("/v1/XLON/holidays", params={"year": 2027}).json()
    assert h["coverage"] == "complete"
    assert h["timezone"] == "Europe/London"
    dates = [x["date"] for x in h["holidays"]]
    # 2027-08-30 is unverified in the fixtures, so it is left out.
    assert dates == ["2027-03-26", "2027-03-29", "2027-12-24", "2027-12-31"]
    half = h["holidays"][2]
    assert half["kind"] == "early_close"
    assert [s for s in half["sessions"] if s["type"] == "continuous"][0]["end"] == "2027-12-24T12:30:00Z"


def test_holidays_include_unverified(client):
    h = client.get("/v1/XLON/holidays", params={"year": 2027, "include_unverified": "true"}).json()
    unverified = [x for x in h["holidays"] if not x["verified"]]
    assert [x["date"] for x in unverified] == ["2027-08-30"]


def test_holidays_outside_coverage(client):
    h = client.get("/v1/XLON/holidays", params={"year": 2026}).json()
    assert (h["coverage"], h["holidays"], h["covered_ranges"]) == ("unknown", [], [])


def test_holidays_unverified_exchange(client):
    h = client.get("/v1/ZZUV/holidays", params={"year": 2027}).json()
    assert h["coverage"] == "unknown"


def test_holidays_requires_year(client):
    r = client.get("/v1/XLON/holidays")
    assert r.status_code == 422
