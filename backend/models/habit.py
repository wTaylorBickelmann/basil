from sqlalchemy import Column, String, Integer, JSON, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class ScheduleType(str, Enum):
    DAILY = "DAILY"
    N_PER_WEEK = "N_PER_WEEK"
    DAYS_OF_WEEK = "DAYS_OF_WEEK"


class TrackingMode(str, Enum):
    CHECKOFF = "CHECKOFF"
    DURATION = "DURATION"


class Habit(BaseModel):
    __tablename__ = "habits"

    name = Column(String, nullable=False)
    goal_id = Column(String, nullable=True)
    schedule = Column(JSON, nullable=False)  # {type, n?, days?}
    default_estimate_minutes = Column(Integer, nullable=True)
    preferred_time_windows = Column(JSON, nullable=True)  # [{start_time, end_time}]
    tracking = Column(JSON, nullable=False)  # {mode, unit?}
