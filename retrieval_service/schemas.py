"""Pydantic models for the retrieval layer."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class StrategyName(str, Enum):
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"


class MetadataFilter(BaseModel):
    """Optional filters applied post-retrieval to narrow results."""

    service: Optional[str] = Field(
        None, description="Filter by service name (partial match on filename/section)"
    )
    file_type: Optional[str] = Field(
        None, description="Filter by document type: md, txt, etc."
    )
    source: Optional[str] = Field(
        None, description="Filter by source folder/section: runbooks, deployments, etc."
    )
    uploaded_after: Optional[datetime] = Field(
        None, description="Only include documents uploaded after this timestamp"
    )
    uploaded_before: Optional[datetime] = Field(
        None, description="Only include documents uploaded before this timestamp"
    )


class RetrievalResult(BaseModel):
    """A single retrieval result with full scoring metadata."""

    chunk_text: str
    filename: str
    section: Optional[str] = None
    document_id: Optional[int] = None
    chunk_index: Optional[int] = None

    # Scoring — populated depending on strategy used
    retrieval_method: str  # "semantic", "keyword", "hybrid"
    semantic_score: Optional[float] = None
    keyword_score: Optional[float] = None
    hybrid_score: Optional[float] = None

    # Unified final score for sorting
    final_score: float = 0.0


class RetrievalRequest(BaseModel):
    """Query parameters for a retrieval call."""

    query: str
    strategy: StrategyName = StrategyName.HYBRID
    top_k: int = Field(default=5, ge=1, le=50)
    filters: Optional[MetadataFilter] = None


class StrategyDebugEntry(BaseModel):
    """Per-strategy ranking data for debug output."""

    strategy: str
    results: List[RetrievalResult]
    latency_ms: float


class RetrievalDebugInfo(BaseModel):
    """Full debug info for a single retrieval query."""

    query: str
    strategy_used: str
    total_latency_ms: float
    per_strategy_rankings: List[StrategyDebugEntry]
    final_results: List[RetrievalResult]
    filters_applied: Optional[MetadataFilter] = None
    timestamp: datetime


class RetrievalStats(BaseModel):
    """Aggregated retrieval statistics."""

    total_queries: int = 0
    avg_latency_ms: float = 0.0
    strategy_usage: dict = {}
    total_indexed_chunks: int = 0
    total_indexed_documents: int = 0


class BenchmarkQueryResult(BaseModel):
    """Result of benchmarking a single query across strategies."""

    query: str
    ground_truth_filenames: List[str]
    strategy_results: dict  # strategy_name -> list of filenames returned
    recall_at_k: dict  # strategy_name -> {k: recall}
    ranking_order: dict  # strategy_name -> ordered list of (filename, score)


class BenchmarkSummary(BaseModel):
    """Summary of a full benchmark run."""

    queries: List[BenchmarkQueryResult]
    avg_recall_at_k: dict  # strategy_name -> {k: avg_recall}
    avg_latency: dict  # strategy_name -> avg ms
