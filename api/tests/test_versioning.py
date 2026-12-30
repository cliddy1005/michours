"""Records are never overwritten: changes insert new versions; the database blocks edits."""

import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError

from michours.db import SessionLocal, engine
from michours.loader import load_dir
from michours.models import SpecialDay

from .conftest import FIXTURES

T1 = datetime(2027, 1, 1, tzinfo=UTC)
T2 = datetime(2027, 2, 1, tzinfo=UTC)
T3 = datetime(2027, 3, 1, tzinfo=UTC)


def load(directory: Path, now: datetime):
    with SessionLocal.begin() as s:
        return load_dir(s, directory, now=now)


def edit(directory: Path, mic: str, fn) -> None:
    p = directory / f"{mic}.yaml"
    data = yaml.safe_load(p.read_text())
    fn(data)
    p.write_text(yaml.safe_dump(data, sort_keys=False))


def rows(mic: str, day: str):
    with SessionLocal() as s:
        return s.scalars(
            select(SpecialDay).where(SpecialDay.mic == mic, SpecialDay.date == date.fromisoformat(day)).order_by(SpecialDay.record_id)
        ).all()


@pytest.fixture
def data_dir(tmp_path, fresh_db):
    d = tmp_path / "data"
    shutil.copytree(FIXTURES, d)
    load(d, T1)
    return d


def test_reload_unchanged_writes_nothing(data_dir):
    report = load(data_dir, T2)
    assert report.inserted == {} and report.superseded == {}


def test_change_inserts_new_version_and_keeps_old(data_dir):
    def rename(d):
        d["special_days"][0]["name"] = "Good Friday (renamed)"

    edit(data_dir, "XLON", rename)
    report = load(data_dir, T2)
    assert report.inserted == {"special_day": 1} and report.superseded == {"special_day": 1}

    old, new = rows("XLON", "2027-03-26")
    assert (old.name, old.valid_from, old.superseded_at) == ("Good Friday", T1, T2)
    assert (new.name, new.valid_from, new.superseded_at) == ("Good Friday (renamed)", T2, None)


def test_removed_record_is_superseded_not_deleted(data_dir):
    edit(data_dir, "XLON", lambda d: d["special_days"].pop(0))
    load(data_dir, T2)
    (row,) = rows("XLON", "2027-03-26")
    assert row.superseded_at == T2


def test_history_accumulates(data_dir):
    for i, t in enumerate((T2, T3)):
        edit(data_dir, "XLON", lambda d, i=i: d["special_days"][0].update(name=f"v{i}"))
        load(data_dir, t)
    versions = rows("XLON", "2027-03-26")
    assert [v.name for v in versions] == ["Good Friday", "v0", "v1"]
    assert [v.superseded_at for v in versions] == [T2, T3, None]


def test_corrected_coverage_range_does_not_collide(data_dir):
    def shrink(d):
        d["coverage"][0]["end"] = "2027-06-30"

    edit(data_dir, "XNYS", shrink)
    report = load(data_dir, T2)
    assert report.superseded.get("coverage") == 1 and report.inserted.get("coverage") == 1


def test_loader_copies_verified_flag_as_written(data_dir):
    (row,) = rows("XLON", "2027-08-30")
    assert row.verified is False


def test_api_reads_only_current_versions(client, data_dir):
    edit(data_dir, "XLON", lambda d: d["special_days"][0].update(name="Good Friday v2"))
    load(data_dir, T2)
    s = client.get("/v1/XLON/status", params={"at": "2027-03-26T10:00:00Z"}).json()
    assert s["day_name"] == "Good Friday v2"


# ---------- database-level protection ----------


def _expect_db_error(sql: str, match: str) -> None:
    with pytest.raises(DBAPIError, match=match), engine.begin() as conn:
        conn.execute(text(sql))


def test_delete_is_blocked(data_dir):
    _expect_db_error("DELETE FROM special_day", "append-only")


def test_truncate_is_blocked(data_dir):
    _expect_db_error("TRUNCATE special_day", "append-only")


def test_update_of_content_is_blocked(data_dir):
    _expect_db_error("UPDATE special_day SET name = 'x'", "only superseded_at")


def test_update_of_verified_is_blocked(data_dir):
    # Verification is a new version written from the YAML, never an in-place edit.
    _expect_db_error("UPDATE exchange SET verified = true", "only superseded_at")


def test_superseded_at_can_be_set_only_once(data_dir):
    with engine.begin() as conn:
        rid = conn.execute(text("SELECT min(record_id) FROM special_day")).scalar()
        conn.execute(text("UPDATE special_day SET superseded_at = now() WHERE record_id = :r"), {"r": rid})
    _expect_db_error(f"UPDATE special_day SET superseded_at = now() WHERE record_id = {rid}", "already superseded")


def test_only_one_current_version_per_key(data_dir):
    _expect_db_error(
        "INSERT INTO special_day (mic, date, kind, name, source_url, checked_at) "
        "VALUES ('XLON', '2027-03-26', 'holiday', 'dup', 'https://x', now())",
        "special_day_current",
    )


def test_overlapping_schedules_are_rejected(data_dir):
    _expect_db_error(
        "INSERT INTO schedule (mic, effective_from, weekdays, sessions, source_url, checked_at) "
        "VALUES ('XLON', '2027-06-01', '{1,2,3,4,5}', '[]', 'https://x', now())",
        "schedule_no_overlap",
    )


def test_row_count_only_grows(data_dir):
    with SessionLocal() as s:
        before = s.scalar(select(func.count()).select_from(SpecialDay))
    edit(data_dir, "XLON", lambda d: d["special_days"].pop())
    load(data_dir, T2)
    with SessionLocal() as s:
        assert s.scalar(select(func.count()).select_from(SpecialDay)) == before
