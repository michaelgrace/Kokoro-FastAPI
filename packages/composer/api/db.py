from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os


def _normalize_database_url(db_url: str) -> str:
    if db_url.startswith("postgres://"):
        db_url = "postgresql://" + db_url[len("postgres://"):]
    if db_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + db_url[len("postgresql://"):]
    return db_url

def _get_database_url():
    # Avoid importing settings eagerly (which triggers complex env parsing) during
    # contexts like Alembic migration bootstrapping. Fallback directly to env var.
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        return _normalize_database_url(db_url)
    try:
        from .config import settings  # local import
        return _normalize_database_url(settings.database_url)
    except Exception:
        # Last resort default (dev scenario). Matches compose default.
        return "postgresql+psycopg://postgres:postgres@db:5432/subs"

engine = create_engine(_get_database_url(), pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)

class Base(DeclarativeBase):
    pass

def get_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
