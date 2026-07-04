import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, ForeignKey, Text
from sqlalchemy.orm import relationship

from core.database import Base


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    
    started_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Execution metrics and state
    execution_times = Column(JSON, nullable=True)
    retrieval_metrics = Column(JSON, nullable=True)
    
    # Stage outputs stored as JSON
    evidence_data = Column(JSON, nullable=True)
    timeline_data = Column(JSON, nullable=True)
    root_cause_data = Column(JSON, nullable=True)
    recommendation_data = Column(JSON, nullable=True)
    confidence_data = Column(JSON, nullable=True)
    
    # Final generated reports
    report_json = Column(JSON, nullable=True)
    report_markdown = Column(Text, nullable=True)

    incident = relationship("Incident")
