import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

BACKEND_DIR = Path(__file__).resolve().parent.parent


def run_alembic(*args, database_url):
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env.setdefault("JWT_SECRET", "test-secret")
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_migrations_create_the_whole_schema_on_an_empty_database(tmp_path):
    db_path = tmp_path / "fresh.db"
    url = f"sqlite:///{db_path}"

    upgrade = run_alembic("upgrade", "head", database_url=url)
    assert upgrade.returncode == 0, upgrade.stderr

    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    assert {"users", "check_ins", "meals", "workout_logs", "transactions", "alembic_version"} <= tables


def test_migrations_can_be_rolled_back(tmp_path):
    db_path = tmp_path / "rollback.db"
    url = f"sqlite:///{db_path}"

    assert run_alembic("upgrade", "head", database_url=url).returncode == 0
    downgrade = run_alembic("downgrade", "base", database_url=url)
    assert downgrade.returncode == 0, downgrade.stderr

    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    # Only the bookkeeping table is left.
    assert "users" not in tables


def test_models_and_migrations_agree(tmp_path):
    """Fails when a model changed without a matching migration."""
    db_path = tmp_path / "drift.db"
    url = f"sqlite:///{db_path}"

    assert run_alembic("upgrade", "head", database_url=url).returncode == 0

    check = run_alembic("check", database_url=url)
    assert check.returncode == 0, check.stdout + check.stderr
    assert "No new upgrade operations detected" in (check.stdout + check.stderr)


def test_the_lifestyle_backfill_uses_the_activity_level_already_stored(tmp_path):
    """Existing rows keep their activity level; nobody is asked to re-enter it."""
    from sqlalchemy import text

    db_path = tmp_path / "backfill.db"
    url = f"sqlite:///{db_path}"

    before = run_alembic("upgrade", "728aa1341bf4", database_url=url)
    assert before.returncode == 0, before.stderr

    engine = create_engine(url)
    with engine.begin() as conn:
        for email, activity in (
            ("moderate@apex.fit", "moderate"),
            ("sedentary@apex.fit", "sedentary"),
            ("active@apex.fit", "active"),
            ("unknown@apex.fit", "couch"),
            ("missing@apex.fit", None),
        ):
            conn.execute(
                text("INSERT INTO users (email, activity_level) VALUES (:email, :activity)"),
                {"email": email, "activity": activity},
            )
    engine.dispose()

    after = run_alembic("upgrade", "head", database_url=url)
    assert after.returncode == 0, after.stderr

    engine = create_engine(url)
    with engine.connect() as conn:
        rows = dict(
            conn.execute(text("SELECT email, lifestyle_activity FROM users")).fetchall()
        )
    engine.dispose()

    assert rows == {
        "moderate@apex.fit": "mixed",
        "sedentary@apex.fit": "desk",
        "active@apex.fit": "on_feet",
        "unknown@apex.fit": None,
        "missing@apex.fit": None,
    }


def test_the_billing_migration_adds_the_queue_and_the_admin_flag(tmp_path):
    """The coach payment queue, and the flag that lets someone review it."""
    db_path = tmp_path / "billing.db"
    url = f"sqlite:///{db_path}"

    upgrade = run_alembic("upgrade", "head", database_url=url)
    assert upgrade.returncode == 0, upgrade.stderr

    engine = create_engine(url)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    queue_columns = {column["name"] for column in inspector.get_columns("coach_payment_requests")}
    indexes = {index["name"] for index in inspector.get_indexes("coach_payment_requests")}
    engine.dispose()

    assert "coach_payment_requests" in tables
    assert {"id", "coach_id", "plan_months", "amount_egp", "method", "reference",
            "proof_url", "status", "created_at", "reviewed_at", "reviewed_by",
            "rejection_reason"} <= queue_columns
    assert {"ix_coach_payment_requests_coach_id", "ix_coach_payment_requests_status"} <= indexes
    assert "is_admin" in user_columns
    # The trainee columns from the earlier migration are still there.
    assert {"injuries", "available_equipment", "preferred_days", "preferred_times"} <= user_columns


def test_the_billing_migration_rolls_back_and_comes_back(tmp_path):
    db_path = tmp_path / "billing_round_trip.db"
    url = f"sqlite:///{db_path}"

    assert run_alembic("upgrade", "head", database_url=url).returncode == 0
    down = run_alembic("downgrade", "e5b2c8d3f4a7", database_url=url)
    assert down.returncode == 0, down.stderr

    engine = create_engine(url)
    inspector = inspect(engine)
    assert "coach_payment_requests" not in set(inspector.get_table_names())
    assert "is_admin" not in {column["name"] for column in inspector.get_columns("users")}
    engine.dispose()

    again = run_alembic("upgrade", "head", database_url=url)
    assert again.returncode == 0, again.stderr

    engine = create_engine(url)
    inspector = inspect(engine)
    assert "coach_payment_requests" in set(inspector.get_table_names())
    assert "is_admin" in {column["name"] for column in inspector.get_columns("users")}
    engine.dispose()


def _create_app_tables(database_url):
    """Let the app create its own tables, the way a deploy did by accident."""
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env.setdefault("JWT_SECRET", "test-secret")
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from app.database import Base, engine; from app import models; "
            "Base.metadata.create_all(bind=engine)",
        ],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_upgrade_survives_a_license_table_the_app_already_created(tmp_path):
    """A deploy once shipped the model without the migration.

    The app created coach_license_codes at import time, the next deploy's
    `alembic upgrade head` hit DuplicateTable and the container died, taking the
    whole site down. The migration has to finish the job instead of assuming an
    empty database.
    """
    db_path = tmp_path / "already_there.db"
    url = f"sqlite:///{db_path}"

    # The real state was a database already at the previous head, with the app
    # then adding the new table on its own before the migration shipped.
    assert run_alembic("upgrade", "b3f7a1c9d2e4", database_url=url).returncode == 0
    created = _create_app_tables(url)
    assert created.returncode == 0, created.stderr

    engine = create_engine(url)
    assert "coach_license_codes" in set(inspect(engine).get_table_names())
    engine.dispose()

    upgrade = run_alembic("upgrade", "head", database_url=url)
    assert upgrade.returncode == 0, upgrade.stderr

    engine = create_engine(url)
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("coach_license_codes")}
    engine.dispose()

    assert {"code", "status", "plan_months", "used_by_coach_id", "used_at"} <= columns


def test_the_license_migration_rolls_back_cleanly(tmp_path):
    db_path = tmp_path / "license_rollback.db"
    url = f"sqlite:///{db_path}"

    assert run_alembic("upgrade", "b3f7a1c9d2e4", database_url=url).returncode == 0
    assert _create_app_tables(url).returncode == 0
    assert run_alembic("upgrade", "head", database_url=url).returncode == 0

    downgrade = run_alembic("downgrade", "b3f7a1c9d2e4", database_url=url)
    assert downgrade.returncode == 0, downgrade.stderr

    engine = create_engine(url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()
    assert "coach_license_codes" not in tables
