from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class AnalysisRequest(BaseModel):
    """Optional extra context the caller can supply alongside the incident."""
    additional_context: Optional[str] = None
    top_k: int = Field(default=3, ge=1, le=10)


class RelevantDocument(BaseModel):
    filename: str
    section: Optional[str] = None
    chunk_text: str
    score: float


class AnalysisResponse(BaseModel):
    incident_id: int
    incident_title: str
    analysis: str
    root_cause_hypothesis: str
    remediation_steps: List[str]
    confidence: str  # "high", "medium", "low"
    relevant_documents: List[RelevantDocument]
    model_used: str


class QueryRequest(BaseModel):
    """Freeform question against the knowledge base."""
    question: str
    top_k: int = Field(default=3, ge=1, le=10)


class QueryResponse(BaseModel):
    question: str
    answer: str
    relevant_documents: List[RelevantDocument]
    model_used: str
