from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum
from enum import Enum
from .base import BaseModel


class BlockSource(str, Enum):
    TASK = "TASK"
    HABIT = "HABIT"
    MANUAL = "MANUAL"


class ScheduledBlock(BaseModel):
    __tablename__ = "scheduled_blocks"

    title = Column(String, nullable=False)
    start = Column(DateTime, nullable=False)
    end = Column(DateTime, nullable=False)
    source = Column(SQLEnum(BlockSource), nullable=False)
    task_id = Column(String, nullable=True)
    habit_id = Column(String, nullable=True)
    locked = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
