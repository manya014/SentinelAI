from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.database import get_db
from .schemas import AnalysisRequest, AnalysisResponse, QueryRequest, QueryResponse
from .analysis_service import AnalysisService

router = APIRouter(prefix="/ai", tags=["ai-analysis"])


def get_analysis_service(db: Session = Depends(get_db)) -> AnalysisService:
    return AnalysisService(db)


@router.post("/analyze/{incident_id}", response_model=AnalysisResponse)
def analyze_incident(
    incident_id: int,
    request: AnalysisRequest = AnalysisRequest(),
    service: AnalysisService = Depends(get_analysis_service),
):
    """Run RAG-powered analysis on an incident.

    Retrieves relevant knowledge base documents, feeds them to the LLM
    along with the incident details, and returns structured analysis.
    """
    result = service.analyze_incident(
        incident_id=incident_id,
        additional_context=request.additional_context,
        top_k=request.top_k,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found.",
        )
    return result


@router.post("/query", response_model=QueryResponse)
def query_knowledge_base(
    request: QueryRequest,
    service: AnalysisService = Depends(get_analysis_service),
):
    """Ask a freeform question and get an answer grounded in the knowledge base."""
    return service.query_knowledge(
        question=request.question,
        top_k=request.top_k,
    )
