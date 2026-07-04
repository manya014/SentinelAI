from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class KnowledgeDocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    uploaded_at: datetime

    class Config:
        from_attributes = True

class DocumentChunkMetadata(BaseModel):
    document_id: int
    filename: str
    file_type: str
    section: Optional[str] = None
    page: Optional[int] = None
    upload_time: str
