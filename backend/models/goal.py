from sqlalchemy import Column, String, Boolean, JSON, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class TimeHorizon(str, Enum):
    WEEK = "WEEK"
    MONTH = "MONTH"
    QUARTER = "QUARTER"
    YEAR = "YEAR"


class MetricType(str, Enum):
    BINARY = "BINARY"
    NUMBER = "NUMBER"
    MILESTONES = "MILESTONES"


class Goal(BaseModel):
    __tablename__ = "goals"

    name = Column(String, nullable=False)
    description = Column(String, default="")
    time_horizon = Column(SQLEnum(TimeHorizon), nullable=True)
    metric = Column(JSON, nullable=True)  # {type, target?, unit?}
    active = Column(Boolean, default=True)
