import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

env_path = Path(__file__).resolve().parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

raw_url = (os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL") or "").strip()
use_sqlite = (
    not raw_url
    or "localhost" in raw_url
    or "127.0.0.1" in raw_url
    or "YOUR_REMOTE_MYSQL_HOST" in raw_url
)

if use_sqlite:
    SQLALCHEMY_DATABASE_URL = "sqlite:///./temp_portal.db"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
    )
else:
    if raw_url.startswith("mysql://"):
        raw_url = raw_url.replace("mysql://", "mysql+pymysql://", 1)
    SQLALCHEMY_DATABASE_URL = raw_url
    engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def init_sqlite_fallback() -> None:
    if not use_sqlite:
        return
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_id TEXT NOT NULL UNIQUE,
                category_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))
        count = conn.execute(text("SELECT COUNT(*) FROM categories")).scalar()
        if not count:
            for name in [
                "Academic & Examination",
                "Campus Facilities & Lab",
                "Harassment & Ragging",
                "Administration & Accounts",
                "Transport & Cafeteria",
                "Other",
            ]:
                conn.execute(
                    text("INSERT INTO categories (name) VALUES (:name)"),
                    {"name": name},
                )


init_sqlite_fallback()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()