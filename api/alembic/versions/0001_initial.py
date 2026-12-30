"""Initial versioned schema.

Revision ID: 0001
Revises:
Create Date: 2026-12-30
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ("exchange", "coverage", "schedule", "special_day")


def _versioned_columns() -> list[sa.Column]:
    return [
        sa.Column("record_id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("superseded_at", sa.DateTime(timezone=True)),
        sa.Column("source_url", sa.Text, nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("note", sa.Text),
    ]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.create_table(
        "exchange",
        *_versioned_columns(),
        sa.Column("mic", sa.String(4), nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("timezone", sa.Text, nullable=False),
        sa.CheckConstraint("mic ~ '^[A-Z0-9]{4}$'", name="exchange_mic_format"),
    )
    op.create_index(
        "exchange_current_mic", "exchange", ["mic"], unique=True,
        postgresql_where=sa.text("superseded_at IS NULL"),
    )

    op.create_table(
        "coverage",
        *_versioned_columns(),
        sa.Column("mic", sa.String(4), nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.CheckConstraint("start_date <= end_date", name="coverage_range_ok"),
    )
    op.execute(
        "ALTER TABLE coverage ADD CONSTRAINT coverage_no_overlap EXCLUDE USING gist "
        "(mic WITH =, daterange(start_date, end_date, '[]') WITH &&) WHERE (superseded_at IS NULL)"
    )

    op.create_table(
        "schedule",
        *_versioned_columns(),
        sa.Column("mic", sa.String(4), nullable=False),
        sa.Column("effective_from", sa.Date, nullable=False),
        sa.Column("effective_to", sa.Date),
        sa.Column("weekdays", sa.ARRAY(sa.SmallInteger), nullable=False),
        sa.Column("sessions", JSONB, nullable=False),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_from <= effective_to", name="schedule_range_ok"
        ),
        sa.CheckConstraint("weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]", name="schedule_weekdays_ok"),
    )
    op.execute(
        "ALTER TABLE schedule ADD CONSTRAINT schedule_no_overlap EXCLUDE USING gist "
        "(mic WITH =, daterange(effective_from, effective_to, '[]') WITH &&) "
        "WHERE (superseded_at IS NULL)"
    )

    op.create_table(
        "special_day",
        *_versioned_columns(),
        sa.Column("mic", sa.String(4), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("sessions", JSONB),
        sa.CheckConstraint(
            "kind IN ('holiday', 'early_close', 'modified_hours')", name="special_day_kind_ok"
        ),
        sa.CheckConstraint("(kind = 'holiday') = (sessions IS NULL)", name="special_day_sessions_ok"),
    )
    op.create_index(
        "special_day_current", "special_day", ["mic", "date"], unique=True,
        postgresql_where=sa.text("superseded_at IS NULL"),
    )

    for t in ("coverage", "schedule", "special_day"):
        op.create_index(f"{t}_mic", t, ["mic"])

    # Never overwrite: block DELETE, and allow UPDATE only to set superseded_at once.
    op.execute(
        """
        CREATE FUNCTION michours_append_only() RETURNS trigger AS $$
        BEGIN
          IF TG_OP IN ('DELETE', 'TRUNCATE') THEN
            RAISE EXCEPTION 'records in % are append-only: % is not allowed', TG_TABLE_NAME, TG_OP;
          END IF;
          IF OLD.superseded_at IS NOT NULL THEN
            RAISE EXCEPTION 'record % in % is already superseded', OLD.record_id, TG_TABLE_NAME;
          END IF;
          IF NEW.superseded_at IS NULL
             OR (to_jsonb(NEW) - 'superseded_at') IS DISTINCT FROM (to_jsonb(OLD) - 'superseded_at') THEN
            RAISE EXCEPTION 'records in % are append-only: only superseded_at may be set', TG_TABLE_NAME;
          END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    for t in TABLES:
        op.execute(
            f"CREATE TRIGGER {t}_append_only BEFORE UPDATE OR DELETE ON {t} "
            f"FOR EACH ROW EXECUTE FUNCTION michours_append_only()"
        )
        op.execute(
            f"CREATE TRIGGER {t}_no_truncate BEFORE TRUNCATE ON {t} "
            f"FOR EACH STATEMENT EXECUTE FUNCTION michours_append_only()"
        )


def downgrade() -> None:
    for t in reversed(TABLES):
        op.drop_table(t)
    op.execute("DROP FUNCTION IF EXISTS michours_append_only()")
