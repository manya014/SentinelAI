from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from core.database import get_db
from .schemas import KnowledgeDocumentResponse
from .service import KnowledgeBaseService
from .embedding_service import embedding_service

router = APIRouter(prefix="/knowledge", tags=["knowledge-base"])


def get_kb_service(db: Session = Depends(get_db)) -> KnowledgeBaseService:
    return KnowledgeBaseService(db)


# ------------------------------------------------------------------
# Document Management
# ------------------------------------------------------------------


@router.post("/upload", response_model=KnowledgeDocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    """Upload a markdown or text file and index it for semantic search."""
    return await service.upload_document(file)


@router.get("/documents", response_model=List[KnowledgeDocumentResponse])
def list_documents(
    skip: int = 0,
    limit: int = 100,
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    """List all indexed knowledge documents."""
    return service.get_documents(skip=skip, limit=limit)


# ------------------------------------------------------------------
# Search
# ------------------------------------------------------------------


@router.post("/search")
def search_knowledge(
    query: str,
    top_k: int = 3,
    service: KnowledgeBaseService = Depends(get_kb_service),
) -> List[Dict[str, Any]]:
    """Semantic search across the knowledge base."""
    return service.search_knowledge(query, top_k=top_k)


# ------------------------------------------------------------------
# Sample Data
# ------------------------------------------------------------------


@router.post("/ingest-sample-data")
def ingest_sample_data(
    service: KnowledgeBaseService = Depends(get_kb_service),
) -> Dict[str, Any]:
    """Bulk-ingest all files from the sample_data/ directory."""
    return service.ingest_sample_data()


# ------------------------------------------------------------------
# Index Stats
# ------------------------------------------------------------------


@router.get("/stats")
def index_stats() -> Dict[str, Any]:
    """Return current FAISS index statistics."""
    return embedding_service.get_index_stats()
