"""Retrieval Service — orchestrates strategies, filters, and debug collection.

This service is completely independent from the LLM.
"""

import time
import logging
from collections import deque, defaultdict
from typing import List, Optional, Dict, Any

from knowledge_base_service.embedding_service import embedding_service
from core.config import settings
from .schemas import (
    RetrievalResult,
    RetrievalRequest,
    MetadataFilter,
    RetrievalDebugInfo,
    RetrievalStats,
    StrategyDebugEntry,
)
from .strategies import get_strategy, HybridStrategy
from .filters import apply_filters
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class RetrievalService:
    """Main retrieval orchestrator — LLM-independent."""

    def __init__(self):
        self._debug_history: deque = deque(
            maxlen=settings.RETRIEVAL_DEBUG_HISTORY
        )
        self._total_queries: int = 0
        self._total_latency_ms: float = 0.0
        self._strategy_usage: Dict[str, int] = defaultdict(int)

    def retrieve(
        self,
        request: RetrievalRequest,
    ) -> List[RetrievalResult]:
        """Execute a retrieval query using the specified strategy.

        Returns filtered, scored results.
        """
        start = time.perf_counter()

        strategy = get_strategy(request.strategy.value)
        all_metadata = embedding_service.get_all_metadata()

        # Collect debug info for per-strategy rankings
        per_strategy_debug: List[StrategyDebugEntry] = []

        if isinstance(strategy, HybridStrategy):
            # Use the detailed method to get component results
            results, sem_results, kw_results = strategy.retrieve_with_components(
                request.query, request.top_k, all_metadata
            )
            sem_elapsed = time.perf_counter() - start
            per_strategy_debug.append(
                StrategyDebugEntry(
                    strategy="semantic",
                    results=sem_results[:request.top_k],
                    latency_ms=sem_elapsed * 1000,
                )
            )
            per_strategy_debug.append(
                StrategyDebugEntry(
                    strategy="keyword",
                    results=kw_results[:request.top_k],
                    latency_ms=sem_elapsed * 1000,  # approximate
                )
            )
        else:
            results = strategy.retrieve(
                request.query, request.top_k, all_metadata
            )
            elapsed_so_far = time.perf_counter() - start
            per_strategy_debug.append(
                StrategyDebugEntry(
                    strategy=strategy.name,
                    results=results,
                    latency_ms=elapsed_so_far * 1000,
                )
            )

        # Apply metadata filters
        results = apply_filters(results, request.filters)

        total_elapsed = (time.perf_counter() - start) * 1000

        # Record debug info
        debug_info = RetrievalDebugInfo(
            query=request.query,
            strategy_used=request.strategy.value,
            total_latency_ms=total_elapsed,
            per_strategy_rankings=per_strategy_debug,
            final_results=results,
            filters_applied=request.filters,
            timestamp=datetime.now(timezone.utc),
        )
        self._debug_history.append(debug_info)
        self._total_queries += 1
        self._total_latency_ms += total_elapsed
        self._strategy_usage[request.strategy.value] += 1

        logger.info(
            "Retrieval [%s] query='%s' returned %d results in %.1fms",
            request.strategy.value,
            request.query[:50],
            len(results),
            total_elapsed,
        )

        return results

    def get_stats(self) -> RetrievalStats:
        """Return aggregated retrieval statistics."""
        index_stats = embedding_service.get_index_stats()
        return RetrievalStats(
            total_queries=self._total_queries,
            avg_latency_ms=(
                self._total_latency_ms / self._total_queries
                if self._total_queries > 0
                else 0.0
            ),
            strategy_usage=dict(self._strategy_usage),
            total_indexed_chunks=index_stats.get("total_vectors", 0),
            total_indexed_documents=index_stats.get("total_documents", 0),
        )

    def get_debug(self) -> List[RetrievalDebugInfo]:
        """Return recent query debug history."""
        return list(self._debug_history)

    def get_last_debug(self) -> Optional[RetrievalDebugInfo]:
        """Return the most recent debug entry."""
        if self._debug_history:
            return self._debug_history[-1]
        return None


# Singleton instance
retrieval_service = RetrievalService()
