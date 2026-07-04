"""Retrieval strategies: Semantic (FAISS), Keyword (BM25), and Hybrid (RRF).

All strategies implement the RetrievalStrategy ABC, making it trivial to add
new backends (Elasticsearch, Qdrant, GraphRAG) in the future.
"""

import logging
import re
from abc import ABC, abstractmethod
from typing import List, Dict, Any

from rank_bm25 import BM25Okapi

from core.config import settings
from knowledge_base_service.embedding_service import embedding_service
from .schemas import RetrievalResult

logger = logging.getLogger(__name__)


# ======================================================================
# Abstract Base
# ======================================================================


class RetrievalStrategy(ABC):
    """Interface for pluggable retrieval strategies.

    To add a new backend (e.g. Elasticsearch, Qdrant, GraphRAG),
    subclass this and implement ``retrieve()`` and ``name``.
    """

    @abstractmethod
    def retrieve(
        self,
        query: str,
        top_k: int,
        all_metadata: List[Dict[str, Any]],
    ) -> List[RetrievalResult]:
        """Retrieve relevant chunks for *query*.

        Parameters
        ----------
        query : str
            The search query.
        top_k : int
            Maximum number of results to return.
        all_metadata : list
            The full metadata store (each entry has ``chunk_text`` and
            other fields). Provided so strategies that maintain their
            own index can stay in sync.
        """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy identifier."""


# ======================================================================
# Semantic Strategy — wraps existing FAISS via EmbeddingService
# ======================================================================


class SemanticStrategy(RetrievalStrategy):
    """Vector similarity search using the existing FAISS index."""

    @property
    def name(self) -> str:
        return "semantic"

    def retrieve(
        self,
        query: str,
        top_k: int,
        all_metadata: List[Dict[str, Any]],
    ) -> List[RetrievalResult]:
        raw_results = embedding_service.search(query, top_k=top_k)
        return [
            RetrievalResult(
                chunk_text=r.get("chunk_text", ""),
                filename=r.get("filename", "unknown"),
                section=r.get("section"),
                document_id=r.get("document_id"),
                chunk_index=r.get("chunk_index"),
                retrieval_method=self.name,
                semantic_score=r.get("score", 0.0),
                final_score=r.get("score", 0.0),
            )
            for r in raw_results
        ]


# ======================================================================
# Keyword Strategy — BM25 over chunk corpus
# ======================================================================


def _tokenize(text: str) -> List[str]:
    """Simple whitespace + punctuation tokenizer for BM25."""
    text = text.lower()
    tokens = re.findall(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", text)
    return tokens


class KeywordStrategy(RetrievalStrategy):
    """BM25 keyword search using rank-bm25."""

    def __init__(self):
        self._bm25: BM25Okapi | None = None
        self._corpus_size: int = 0  # track metadata length to detect changes

    @property
    def name(self) -> str:
        return "keyword"

    def _ensure_index(self, all_metadata: List[Dict[str, Any]]) -> None:
        """Rebuild the BM25 index if the corpus has changed."""
        if self._bm25 is not None and self._corpus_size == len(all_metadata):
            return

        if not all_metadata:
            self._bm25 = None
            self._corpus_size = 0
            return

        corpus = [_tokenize(m.get("chunk_text", "")) for m in all_metadata]
        self._bm25 = BM25Okapi(corpus)
        self._corpus_size = len(all_metadata)
        logger.info("BM25 index rebuilt with %d documents.", self._corpus_size)

    def retrieve(
        self,
        query: str,
        top_k: int,
        all_metadata: List[Dict[str, Any]],
    ) -> List[RetrievalResult]:
        self._ensure_index(all_metadata)

        if self._bm25 is None or self._corpus_size == 0:
            logger.warning("BM25 index is empty.")
            return []

        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        scores = self._bm25.get_scores(query_tokens)

        # Get top-k indices
        scored_indices = sorted(
            enumerate(scores), key=lambda x: x[1], reverse=True
        )[:top_k]

        results = []
        for idx, score in scored_indices:
            if score <= 0:
                continue
            m = all_metadata[idx]
            results.append(
                RetrievalResult(
                    chunk_text=m.get("chunk_text", ""),
                    filename=m.get("filename", "unknown"),
                    section=m.get("section"),
                    document_id=m.get("document_id"),
                    chunk_index=m.get("chunk_index"),
                    retrieval_method=self.name,
                    keyword_score=float(score),
                    final_score=float(score),
                )
            )

        return results


# ======================================================================
# Hybrid Strategy — RRF fusion of Semantic + Keyword
# ======================================================================


class HybridStrategy(RetrievalStrategy):
    """Executes semantic and keyword search, merges with Reciprocal Rank Fusion."""

    def __init__(self):
        self.semantic = SemanticStrategy()
        self.keyword = KeywordStrategy()

    @property
    def name(self) -> str:
        return "hybrid"

    def retrieve(
        self,
        query: str,
        top_k: int,
        all_metadata: List[Dict[str, Any]],
    ) -> List[RetrievalResult]:
        # Fetch more from each strategy so RRF has a good pool
        fetch_k = top_k * 2

        semantic_results = self.semantic.retrieve(query, fetch_k, all_metadata)
        keyword_results = self.keyword.retrieve(query, fetch_k, all_metadata)

        merged = self._rrf_merge(semantic_results, keyword_results, top_k)
        return merged

    def retrieve_with_components(
        self,
        query: str,
        top_k: int,
        all_metadata: List[Dict[str, Any]],
    ) -> tuple:
        """Like retrieve() but also returns the per-strategy raw results.

        Returns (merged, semantic_results, keyword_results).
        """
        fetch_k = top_k * 2
        semantic_results = self.semantic.retrieve(query, fetch_k, all_metadata)
        keyword_results = self.keyword.retrieve(query, fetch_k, all_metadata)
        merged = self._rrf_merge(semantic_results, keyword_results, top_k)
        return merged, semantic_results, keyword_results

    @staticmethod
    def _chunk_key(result: RetrievalResult) -> str:
        """Unique key for a chunk across strategies."""
        return f"{result.filename}::{result.document_id}::{result.chunk_index}"

    def _rrf_merge(
        self,
        semantic_results: List[RetrievalResult],
        keyword_results: List[RetrievalResult],
        top_k: int,
    ) -> List[RetrievalResult]:
        """Merge two ranked lists using Reciprocal Rank Fusion.

        RRF_score(d) = sum over strategies: 1 / (k + rank(d))
        """
        k = settings.RRF_K
        score_map: Dict[str, Dict[str, Any]] = {}

        # Process semantic results
        for rank, result in enumerate(semantic_results):
            key = self._chunk_key(result)
            if key not in score_map:
                score_map[key] = {
                    "result": result,
                    "rrf_score": 0.0,
                    "semantic_score": None,
                    "keyword_score": None,
                }
            score_map[key]["rrf_score"] += 1.0 / (k + rank + 1)
            score_map[key]["semantic_score"] = result.semantic_score

        # Process keyword results
        for rank, result in enumerate(keyword_results):
            key = self._chunk_key(result)
            if key not in score_map:
                score_map[key] = {
                    "result": result,
                    "rrf_score": 0.0,
                    "semantic_score": None,
                    "keyword_score": None,
                }
            score_map[key]["rrf_score"] += 1.0 / (k + rank + 1)
            score_map[key]["keyword_score"] = result.keyword_score

        # Build merged results
        merged_items = sorted(
            score_map.values(), key=lambda x: x["rrf_score"], reverse=True
        )[:top_k]

        results = []
        for item in merged_items:
            r = item["result"]
            results.append(
                RetrievalResult(
                    chunk_text=r.chunk_text,
                    filename=r.filename,
                    section=r.section,
                    document_id=r.document_id,
                    chunk_index=r.chunk_index,
                    retrieval_method="hybrid",
                    semantic_score=item["semantic_score"],
                    keyword_score=item["keyword_score"],
                    hybrid_score=item["rrf_score"],
                    final_score=item["rrf_score"],
                )
            )

        return results


# ======================================================================
# Strategy Registry
# ======================================================================

STRATEGY_REGISTRY: Dict[str, RetrievalStrategy] = {}


def get_strategy(name: str) -> RetrievalStrategy:
    """Get or create a strategy instance by name."""
    if name not in STRATEGY_REGISTRY:
        if name == "semantic":
            STRATEGY_REGISTRY[name] = SemanticStrategy()
        elif name == "keyword":
            STRATEGY_REGISTRY[name] = KeywordStrategy()
        elif name == "hybrid":
            STRATEGY_REGISTRY[name] = HybridStrategy()
        else:
            raise ValueError(
                f"Unknown strategy '{name}'. "
                f"Available: {list(STRATEGY_REGISTRY.keys()) + ['semantic', 'keyword', 'hybrid']}"
            )
    return STRATEGY_REGISTRY[name]
