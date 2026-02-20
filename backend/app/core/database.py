"""
LBBS Database Configuration
=============================
Sets up the SQLAlchemy engine, session factory, and base class
for all ORM models.
"""

import uuid as uuid_pkg
from sqlalchemy import create_engine, String
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.types import TypeDecorator
from app.core.config import settings


# ---------------------------------------------------------------
# Cross-Database UUID Type
# ---------------------------------------------------------------
# PostgreSQL has a native UUID column type, but SQLite doesn't.
# This custom type stores UUIDs as 36-character strings (works
# everywhere) but converts them to Python UUID objects automatically.
class GUID(TypeDecorator):
    """Platform-independent UUID type.
    Uses String(36) for storage, works on both PostgreSQL and SQLite.
    """
    impl = String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        """Convert UUID to string before saving to database."""
        if value is not None:
            return str(value)

    def process_result_value(self, value, dialect):
        """Convert string back to UUID when reading from database."""
        if value is not None:
            return uuid_pkg.UUID(value)


# ---------------------------------------------------------------
# Database Engine
# ---------------------------------------------------------------
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=settings.DEBUG,
    connect_args=connect_args,
)


# ---------------------------------------------------------------
# Session Factory
# ---------------------------------------------------------------
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ---------------------------------------------------------------
# Declarative Base
# ---------------------------------------------------------------
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------
# Dependency Injection for FastAPI
# ---------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
