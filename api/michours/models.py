"""Versioned record tables.

Every row is immutable once written. A change is a new row; the previous row gets
`superseded_at` set exactly once. A database trigger (see the initial migration)
rejects DELETE and any other UPDATE.

- valid_from / superseded_at: when this version of the record was current in *our* store.
- effective_from / effective_to (schedule only): which trading dates the schedule applies to.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

VERSIONED_TABLES = ("exchange", "coverage", "schedule", "special_day")


class Base(DeclarativeBase):
    pass


class Versioned:
    record_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    note: Mapped[str | None] = mapped_column(Text)


class Exchange(Versioned, Base):
    __tablename__ = "exchange"
    mic: Mapped[str] = mapped_column(String(4), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)


class Coverage(Versioned, Base):
    """A date range for which the holiday and early-close list is complete."""

    __tablename__ = "coverage"
    __table_args__ = (CheckConstraint("start_date <= end_date", name="coverage_range_ok"),)
    mic: Mapped[str] = mapped_column(String(4), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)


class Schedule(Versioned, Base):
    """Regular weekly sessions, in exchange-local time, for a range of trading dates."""

    __tablename__ = "schedule"
    __table_args__ = (
        CheckConstraint(
            "effective_to IS NULL OR effective_from <= effective_to", name="schedule_range_ok"
        ),
    )
    mic: Mapped[str] = mapped_column(String(4), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    weekdays: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), nullable=False)
    sessions: Mapped[list[dict]] = mapped_column(JSONB, nullable=False)


class SpecialDay(Versioned, Base):
    """A full closure, an early close, or a day with other modified hours."""

    __tablename__ = "special_day"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('holiday', 'early_close', 'modified_hours')", name="special_day_kind_ok"
        ),
        CheckConstraint(
            "(kind = 'holiday') = (sessions IS NULL)", name="special_day_sessions_ok"
        ),
    )
    mic: Mapped[str] = mapped_column(String(4), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    sessions: Mapped[list[dict] | None] = mapped_column(JSONB(none_as_null=True))
