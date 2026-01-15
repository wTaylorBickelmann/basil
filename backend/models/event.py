from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class EventKind(str, Enum):
    PERSONAL = "PERSONAL"
    WORK = "WORK"
    OTHER = "OTHER"


class Event(BaseModel):
    __tablename__ = "events"

    title = Column(String, nullable=False)
    notes = Column(String, default="")
    start = Column(DateTime, nullable=False)
    end = Column(DateTime, nullable=False)
    kind = Column(SQLEnum(EventKind), default=EventKind.PERSONAL)
    locked = Column(Boolean, default=True)
