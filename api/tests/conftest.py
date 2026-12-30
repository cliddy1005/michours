"""Test setup.

Tests run against a real Postgres database (michours_test, created by
docker/create-test-db.sql) so the append-only triggers and constraints are exercised.
Start it with `docker compose up -d db`.

Fixture data in tests/fixtures is TEST DATA ONLY. It mirrors published schedules but is
marked verified: true so the status logic can be tested; it is never loaded into the
real database.
"""

import os
from datetime import UTC, datetime
from pathlib import Path

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://michours:michours@localhost:5433/michours_test"
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from michours.db import SessionLocal, engine  # noqa: E402
from michours.loader import load_dir  # noqa: E402
from michours.main import app  # noqa: E402

API_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
LOAD_TIME = datetime(2027, 1, 1, tzinfo=UTC)


def reset_database() -> None:
    engine.dispose()
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
        conn.execute(text("DROP FUNCTION IF EXISTS michours_append_only() CASCADE"))
    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    command.upgrade(cfg, "head")


def load_fixtures(directory: Path = FIXTURES) -> None:
    with SessionLocal.begin() as session:
        load_dir(session, directory, now=LOAD_TIME)


@pytest.fixture(scope="session")
def client() -> TestClient:
    reset_database()
    load_fixtures()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def fresh_db() -> None:
    """A clean, empty schema for tests that write data. Restores fixtures afterwards."""
    reset_database()
    yield
    reset_database()
    load_fixtures()
