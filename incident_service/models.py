from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from core.database import Base

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    service = Column(String, index=True, nullable=False)
    severity = Column(String, index=True, nullable=False)  # e.g., SEV-1, SEV-2
    status = Column(String, index=True, nullable=False, default="Open")
    description = Column(Text, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
