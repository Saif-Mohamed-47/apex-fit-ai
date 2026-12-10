from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

import logging
import os
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV in ("production", "prod")

# In production the database must be the one that was configured. Falling back to a
# local SQLite file there would start the API on an empty database while every
# request looks fine, so production fails loudly instead. Development keeps the
# convenience fallback so a missing Postgres container does not block anyone.
_configured_url = os.getenv("DATABASE_URL")
DATABASE_URL = _configured_url or "sqlite:///./apexfit.db"

if IS_PRODUCTION and not _configured_url:
    raise RuntimeError(
        "DATABASE_URL is not set and APP_ENV=production. Refusing to start on a local "
        "SQLite file; set DATABASE_URL to the production database."
    )

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}


def _connect(url: str):
    engine = create_engine(url, connect_args=connect_args if url.startswith("sqlite") else {})
    with engine.connect():
        pass
    return engine


try:
    engine = _connect(DATABASE_URL)
except Exception as exc:
    if IS_PRODUCTION:
        raise RuntimeError(
            f"Could not connect to DATABASE_URL ({DATABASE_URL}) with APP_ENV=production: {exc}. "
            "Refusing to fall back to a local SQLite file."
        ) from exc

    logger.warning(
        "Could not connect to DATABASE_URL (%s): %s. Falling back to local SQLite ./apexfit.db.",
        DATABASE_URL,
        exc,
    )
    DATABASE_URL = "sqlite:///./apexfit.db"
    engine = _connect(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db_migrations():
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            if engine.dialect.name == "sqlite":
                res = conn.execute(text("PRAGMA table_info(users)"))
                cols = [r[1] for r in res.fetchall()]
                if cols:
                    if "subscription_tier" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN subscription_tier VARCHAR DEFAULT 'free'"))
                    if "ai_messages_today" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN ai_messages_today INTEGER DEFAULT 0"))
                    if "last_ai_message_date" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN last_ai_message_date DATE"))
                    if "is_coach_active" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN is_coach_active BOOLEAN DEFAULT 0"))
                    if "coach_bio" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN coach_bio VARCHAR"))
                    if "coach_avatar_url" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN coach_avatar_url VARCHAR"))
                    if "coach_rating" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN coach_rating FLOAT"))
                    if "coach_rating_count" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN coach_rating_count INTEGER"))
                    if "coach_joined_date" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN coach_joined_date DATE"))
                    if "subscription_expires_at" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN subscription_expires_at DATE"))
                    if "full_name" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN full_name VARCHAR"))
                    if "phone_number" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN phone_number VARCHAR"))
                    if "supabase_user_id" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN supabase_user_id VARCHAR"))
                    if "injuries" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN injuries TEXT"))
                    if "available_equipment" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN available_equipment TEXT"))
                    if "preferred_days" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN preferred_days VARCHAR"))
                    if "preferred_times" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN preferred_times VARCHAR"))
                    if "avatar_url" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN avatar_url VARCHAR"))
                    if "is_admin" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN is_admin BOOLEAN DEFAULT 0 NOT NULL"))
                    if "is_suspended" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN is_suspended BOOLEAN DEFAULT 0 NOT NULL"))
                    if "last_seen_at" not in cols:
                        conn.execute(text("ALTER TABLE users ADD COLUMN last_seen_at DATETIME"))
                # The coach's messages gained a read marker. A database created
                # before it would answer 500 on /notifications until this runs.
                res = conn.execute(text("PRAGMA table_info(coach_messages)"))
                message_cols = [r[1] for r in res.fetchall()]
                if message_cols and "read_at" not in message_cols:
                    conn.execute(text("ALTER TABLE coach_messages ADD COLUMN read_at DATETIME"))
                conn.commit()
    except Exception as e:
        logger.warning("SQLite column migration skipped: %s", e)

init_db_migrations()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

