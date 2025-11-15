from sqlalchemy import Column, Integer, String, Enum, DateTime, func
from .database import Base

import enum

class WidgetStatus(str, enum.Enum):
    pending = 'pending'
    success = 'success'
    failed = 'failed'


class Widget(Base):
    __tablename__ = 'widgets'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    complexity_score = Column(Integer, nullable=False)
    status = Column(Enum(WidgetStatus), nullable=False, default=WidgetStatus.pending)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

