import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEAD_POSTGRES = "postgresql://nobody:nobody@127.0.0.1:1/nothere"


def import_database(**env_overrides):
    """Imports app.database in a clean interpreter so the module-level connect runs."""
    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "APP_ENV")}
    env.update(env_overrides)
    env["JWT_SECRET"] = env.get("JWT_SECRET", "test-secret")
    return subprocess.run(
        [sys.executable, "-c", "import app.database as d; print('URL=' + d.DATABASE_URL)"],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_production_refuses_to_fall_back_to_sqlite(tmp_path):
    result = import_database(APP_ENV="production", DATABASE_URL=DEAD_POSTGRES)

    assert result.returncode != 0
    assert "Refusing to fall back to a local SQLite file" in result.stderr
    # It must not have quietly switched to SQLite.
    assert "URL=sqlite" not in result.stdout


def test_production_without_a_database_url_does_not_start(tmp_path):
    result = import_database(APP_ENV="production")

    assert result.returncode != 0
    assert "DATABASE_URL is not set" in result.stderr


def test_development_still_falls_back_to_sqlite():
    result = import_database(APP_ENV="development", DATABASE_URL=DEAD_POSTGRES)

    assert result.returncode == 0, result.stderr
    assert "URL=sqlite" in result.stdout


def test_development_without_a_database_url_uses_sqlite():
    result = import_database(APP_ENV="development")

    assert result.returncode == 0, result.stderr
    assert "URL=sqlite" in result.stdout


def test_production_accepts_an_explicit_sqlite_database(tmp_path):
    """An explicit SQLite URL is a deliberate choice, so production honours it."""
    db_file = tmp_path / "explicit.db"
    result = import_database(APP_ENV="production", DATABASE_URL=f"sqlite:///{db_file}")

    assert result.returncode == 0, result.stderr
    assert f"URL=sqlite:///{db_file}" in result.stdout
