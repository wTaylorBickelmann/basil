from sqlalchemy import Column, String, DateTime, JSON, Enum as SQLEnum
from enum import Enum
from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class OperationSource(str, Enum):
    USER_UI = "USER_UI"
    ASSISTANT = "ASSISTANT"


class OperationType(str, Enum):
    UPSERT_TASK = "UPSERT_TASK"
    DELETE_TASK = "DELETE_TASK"
    UPSERT_PROJECT = "UPSERT_PROJECT"
    DELETE_PROJECT = "DELETE_PROJECT"
    UPSERT_GOAL = "UPSERT_GOAL"
    DELETE_GOAL = "DELETE_GOAL"
    UPSERT_HABIT = "UPSERT_HABIT"
    DELETE_HABIT = "DELETE_HABIT"
    UPSERT_EVENT = "UPSERT_EVENT"
    DELETE_EVENT = "DELETE_EVENT"
    UPSERT_BLOCK = "UPSERT_BLOCK"
    DELETE_BLOCK = "DELETE_BLOCK"
    UPDATE_PROFILE = "UPDATE_PROFILE"


class Operation(Base):
    __tablename__ = "operations"

    op_id = Column(String, primary_key=True)
    ts = Column(DateTime, nullable=False, default=datetime.utcnow)
    source = Column(SQLEnum(OperationSource), nullable=False)
    type = Column(SQLEnum(OperationType), nullable=False)
    payload = Column(JSON, nullable=False)
