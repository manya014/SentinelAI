from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from core.database import Base

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True, nullable=False)
    file_type = Column(String, nullable=False)
    status = Column(String, default="Indexing", nullable=False) # Indexing, Complete, Failed
    
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
