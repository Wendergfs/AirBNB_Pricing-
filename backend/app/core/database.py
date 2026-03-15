from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ListingDB(Base):
    __tablename__ = "listings"
    id                = Column(Integer, primary_key=True, index=True)
    city              = Column(String, index=True)
    neighbourhood     = Column(String)
    room_type         = Column(String)
    property_type     = Column(String)
    bedrooms          = Column(Float)
    bathrooms         = Column(Float)
    accommodates      = Column(Integer)
    latitude          = Column(Float)
    longitude         = Column(Float)
    review_score      = Column(Float)
    number_of_reviews = Column(Integer)
    availability_365  = Column(Integer)
    actual_price      = Column(Float)
    predicted_price   = Column(Float)
    currency          = Column(String, default="USD")
    created_at        = Column(DateTime, default=datetime.utcnow)


class PredictionLog(Base):
    __tablename__ = "prediction_logs"
    id              = Column(Integer, primary_key=True, index=True)
    city            = Column(String)
    room_type       = Column(String)
    bedrooms        = Column(Float)
    review_score    = Column(Float)
    predicted_price = Column(Float)
    created_at      = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from app.auth.models import UserDB  # noqa — registers with Base
    Base.metadata.create_all(bind=engine)
