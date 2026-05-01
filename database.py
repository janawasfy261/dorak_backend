"""
database.py — SQLAlchemy engine & session factory
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ── Connection URL ────────────────────────────────────────────────────────────
# Set DATABASE_URL in your .env or environment variables.
# Examples:
#   MySQL  : mysql+pymysql://root:password@localhost/queue_management_db
#   SQLite : sqlite:///./dorak.db   ← zero-config for local dev
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:@localhost/queue_management_db"
)
engine = create_engine(
    DATABASE_URL,
    # For MySQL: keep connections alive
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
