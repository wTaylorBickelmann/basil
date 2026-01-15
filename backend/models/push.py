from sqlalchemy import Column, String, DateTime, JSON
from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"

    id = Column(String, primary_key=True)
    device_id = Column(String, nullable=False, unique=True)
    subscription = Column(JSON, nullable=False)  # Web Push subscription object
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
