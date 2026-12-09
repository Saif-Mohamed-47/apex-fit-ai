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
