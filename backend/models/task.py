from sqlalchemy import Column, String, Integer, JSON, Date, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class TaskStatus(str, Enum):
    INBOX = "INBOX"
    NEXT = "NEXT"
    SCHEDULED = "SCHEDULED"
    WAITING = "WAITING"
    SOMEDAY = "SOMEDAY"
    DONE = "DONE"


class EnergyLevel(str, Enum):
    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"


class Task(BaseModel):
    __tablename__ = "tasks"

    title = Column(String, nullable=False)
    notes = Column(String, default="")
    status = Column(SQLEnum(TaskStatus), nullable=False, default=TaskStatus.INBOX)
    project_id = Column(String, nullable=True)
    goal_id = Column(String, nullable=True)
    habit_id = Column(String, nullable=True)
    tags = Column(JSON, default=list)  # list of strings
    priority = Column(Integer, default=0)  # 0-3
    estimate_minutes = Column(Integer, nullable=True)
    due_date = Column(Date, nullable=True)
    due_window = Column(JSON, nullable=True)  # {start: datetime, end: datetime}
    energy = Column(SQLEnum(EnergyLevel), nullable=True)
    last_scheduled_block_id = Column(String, nullable=True)
