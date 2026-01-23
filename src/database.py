"""Database setup and models."""

from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from .config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Order(Base):
    """Order tracking model."""

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    monday_item_id = Column(String, unique=True, index=True)
    project_name = Column(String)
    customer_email = Column(String)
    customer_address = Column(String, nullable=True)
    item_value = Column(Float, nullable=True)
    status = Column(String, default="pending_address")
    # Status values: pending_address, address_received, label_created, notified, error
    email_thread_id = Column(String, nullable=True)
    tracking_number = Column(String, nullable=True)
    label_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    """Create all database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
