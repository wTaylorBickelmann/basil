from sqlalchemy import Column, String, JSON
from .base import BaseModel


class UserProfile(BaseModel):
    __tablename__ = "user_profiles"

    timezone = Column(String, default="UTC")
    work_hours = Column(JSON, nullable=False)  # {weekdays: {start, end}, weekend?: {start, end}}
    checkin_schedule = Column(JSON, default=dict)  # {morning?, evening?, weekly?}
    personal_facts = Column(JSON, default=list)  # [{key, value, confidence, updated_at}]
    preferences = Column(JSON, default=dict)  # {scheduling_style, focus_blocks, break_length, ...}
