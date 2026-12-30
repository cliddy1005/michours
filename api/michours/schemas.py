"""Validation for the per-exchange YAML data files."""

from __future__ import annotations

import re
from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class SessionType(StrEnum):
    # Regular-hours trading
    opening_auction = "opening_auction"
    continuous = "continuous"
    intraday_auction = "intraday_auction"
    closing_auction = "closing_auction"
    closing_price_crossing = "closing_price_crossing"
    trade_at_close = "trade_at_close"
    # Extended-hours trading
    early_trading = "early_trading"
    late_trading = "late_trading"
    retail_early = "retail_early"
    retail_late = "retail_late"
    # Scheduled periods with no matching
    pre_open = "pre_open"
    post_close = "post_close"
    lunch_break = "lunch_break"


REGULAR = {
    SessionType.opening_auction,
    SessionType.continuous,
    SessionType.intraday_auction,
    SessionType.closing_auction,
    SessionType.closing_price_crossing,
    SessionType.trade_at_close,
}
EXTENDED = {
    SessionType.early_trading,
    SessionType.late_trading,
    SessionType.retail_early,
    SessionType.retail_late,
}
TRADING = REGULAR | EXTENDED


def category(t: str) -> str:
    st = SessionType(t)
    if st in REGULAR:
        return "regular"
    if st in EXTENDED:
        return "extended"
    return "no_trading"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Provenance(Strict):
    source_url: str = Field(pattern=r"^https://")
    checked_at: datetime
    verified: bool = False
    note: str | None = None

    @field_validator("checked_at")
    @classmethod
    def _aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("checked_at must include a time zone, e.g. 2026-12-30T18:00:00Z")
        return v


class SessionIn(Strict):
    type: SessionType
    name: str
    start: str
    end: str
    note: str | None = None

    @model_validator(mode="after")
    def _times(self) -> SessionIn:
        for v in (self.start, self.end):
            if not HHMM.match(v):
                raise ValueError(f"time {v!r} must be HH:MM")
        if self.start >= self.end:
            raise ValueError(f"session {self.name!r} must end after it starts")
        return self


class CoverageIn(Provenance):
    start: date
    end: date

    @model_validator(mode="after")
    def _range(self) -> CoverageIn:
        if self.start > self.end:
            raise ValueError("coverage start must be on or before end")
        return self


class ScheduleIn(Provenance):
    effective_from: date
    effective_to: date | None = None
    weekdays: list[int]
    sessions: list[SessionIn] = Field(min_length=1)

    @field_validator("weekdays")
    @classmethod
    def _weekdays(cls, v: list[int]) -> list[int]:
        if not v or any(d not in range(1, 8) for d in v) or len(set(v)) != len(v):
            raise ValueError("weekdays must be distinct ISO weekday numbers 1-7")
        return sorted(v)


class SpecialDayIn(Provenance):
    date: date
    kind: Literal["holiday", "early_close", "modified_hours"]
    name: str
    sessions: list[SessionIn] | None = None

    @model_validator(mode="after")
    def _sessions(self) -> SpecialDayIn:
        if (self.kind == "holiday") != (self.sessions is None):
            raise ValueError("holidays have no sessions; early_close and modified_hours need them")
        return self


class ExchangeFile(Provenance):
    mic: str = Field(pattern=r"^[A-Z0-9]{4}$")
    name: str
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    timezone: str
    coverage: list[CoverageIn] = []
    schedules: list[ScheduleIn] = []
    special_days: list[SpecialDayIn] = []

    @field_validator("timezone")
    @classmethod
    def _tz(cls, v: str) -> str:
        try:
            ZoneInfo(v)
        except ZoneInfoNotFoundError as e:
            raise ValueError(f"unknown IANA time zone {v!r}") from e
        return v

    @model_validator(mode="after")
    def _unique(self) -> ExchangeFile:
        days = [d.date for d in self.special_days]
        if len(days) != len(set(days)):
            raise ValueError("each date may appear only once in special_days")
        return self
