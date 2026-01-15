from sqlalchemy import Column, String, DateTime, JSON, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class CheckInType(str, Enum):
    MORNING = "MORNING"
    EVENING = "EVENING"
    WEEKLY = "WEEKLY"


class CheckIn(BaseModel):
    __tablename__ = "checkins"

    type = Column(SQLEnum(CheckInType), nullable=False)
    scheduled_for = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    transcript = Column(String, default="")
    summary = Column(String, default="")
    extracted_updates = Column(JSON, default=list)  # list of Operation dicts
