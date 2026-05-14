from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _sync_legacy_sqlite_schema() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return

    migrations = {
        "users": {
            "company": "ALTER TABLE users ADD COLUMN company VARCHAR(120)",
            "avatar_url": "ALTER TABLE users ADD COLUMN avatar_url TEXT",
        },
        "properties": {
            "image_url": "ALTER TABLE properties ADD COLUMN image_url TEXT",
        },
        "prediction_logs": {
            "user_id": "ALTER TABLE prediction_logs ADD COLUMN user_id INTEGER",
            "property_id": "ALTER TABLE prediction_logs ADD COLUMN property_id INTEGER",
            "zone": "ALTER TABLE prediction_logs ADD COLUMN zone VARCHAR(120)",
            "property_type": "ALTER TABLE prediction_logs ADD COLUMN property_type VARCHAR(80)",
            "currency": "ALTER TABLE prediction_logs ADD COLUMN currency VARCHAR(12) DEFAULT 'USD'",
            "confidence_low": "ALTER TABLE prediction_logs ADD COLUMN confidence_low FLOAT",
            "confidence_high": "ALTER TABLE prediction_logs ADD COLUMN confidence_high FLOAT",
            "occupancy_rate": "ALTER TABLE prediction_logs ADD COLUMN occupancy_rate FLOAT",
            "revenue_estimate": "ALTER TABLE prediction_logs ADD COLUMN revenue_estimate FLOAT",
            "competitiveness_score": "ALTER TABLE prediction_logs ADD COLUMN competitiveness_score FLOAT",
            "request_payload": "ALTER TABLE prediction_logs ADD COLUMN request_payload JSON",
            "response_payload": "ALTER TABLE prediction_logs ADD COLUMN response_payload JSON",
        },
    }

    inspector = inspect(engine)
    with engine.begin() as connection:
        for table_name, table_migrations in migrations.items():
            if not inspector.has_table(table_name):
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, statement in table_migrations.items():
                if column_name not in existing_columns:
                    connection.execute(text(statement))


def init_db() -> None:
    from app.models.domain import NotificationDB, PredictionLog, PropertyDB  # noqa: F401
    from app.auth.models import UserDB  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _sync_legacy_sqlite_schema()
