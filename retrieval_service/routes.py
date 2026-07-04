"""REST API routes for the advanced retrieval layer."""

from fastapi import APIRouter
from typing import List, Optional

from .schemas import (
    RetrievalRequest,
    RetrievalResult,
    RetrievalStats,
    RetrievalDebugInfo,
    MetadataFilter,
    StrategyName,
)
from .service import retrieval_service

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


# ------------------------------------------------------------------
# Search
# ------------------------------------------------------------------


@router.post("/search", response_model=List[RetrievalResult])
def retrieval_search(request: RetrievalRequest):
    """Unified retrieval endpoint with strategy selection and metadata filters.

    Strategies:
    - **semantic**: FAISS vector similarity (existing)
    - **keyword**: BM25 keyword matching (new)
    - **hybrid**: RRF fusion of semantic + keyword (default)

    Optional metadata filters narrow results post-retrieval.
    """
    return retrieval_service.retrieve(request)


@router.post("/search/simple", response_model=List[RetrievalResult])
def retrieval_search_simple(
    query: str,
    strategy: StrategyName = StrategyName.HYBRID,
    top_k: int = 5,
    service_filter: Optional[str] = None,
    file_type_filter: Optional[str] = None,
    source_filter: Optional[str] = None,
):
    """Simplified search endpoint using query parameters instead of a JSON body."""
    filters = None
    if any([service_filter, file_type_filter, source_filter]):
        filters = MetadataFilter(
            service=service_filter,
            file_type=file_type_filter,
            source=source_filter,
        )

    request = RetrievalRequest(
        query=query,
        strategy=strategy,
        top_k=top_k,
        filters=filters,
    )
    return retrieval_service.retrieve(request)


# ------------------------------------------------------------------
# Stats & Debug
# ------------------------------------------------------------------


@router.get("/stats", response_model=RetrievalStats)
def retrieval_stats():
    """Aggregated retrieval statistics.

    Shows total queries, average latency, strategy usage breakdown,
    and index size information.
    """
    return retrieval_service.get_stats()


@router.get("/debug", response_model=List[RetrievalDebugInfo])
def retrieval_debug():
    """Debug view of recent retrieval queries.

    Shows how documents were ranked by each strategy, pre/post-fusion
    scores, filters applied, and timing data. Useful for understanding
    why certain documents ranked higher than others.
    """
    return retrieval_service.get_debug()


@router.get("/debug/last", response_model=Optional[RetrievalDebugInfo])
def retrieval_debug_last():
    """Debug info for the most recent query only."""
    return retrieval_service.get_last_debug()
