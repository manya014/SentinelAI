import os
import json
import logging
import numpy as np
from typing import List, Dict, Any, Optional

from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Manages document embeddings and FAISS vector search index."""

    def __init__(self):
        self._model: Optional[SentenceTransformer] = None
        self._index = None  # FAISS index (lazy loaded)
        self._metadata: List[Dict[str, Any]] = []
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )
        self._load_index()

    # ------------------------------------------------------------------
    # Model loading (lazy)
    # ------------------------------------------------------------------

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            logger.info(
                "Loading embedding model: %s", settings.EMBEDDING_MODEL_NAME
            )
            self._model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME, device='cpu')
            logger.info("Embedding model loaded successfully.")
        return self._model

    @property
    def embedding_dim(self) -> int:
        return self.model.get_sentence_embedding_dimension()

    # ------------------------------------------------------------------
    # Index persistence
    # ------------------------------------------------------------------

    def _ensure_data_dir(self) -> None:
        data_dir = os.path.dirname(settings.FAISS_INDEX_PATH)
        if data_dir:
            os.makedirs(data_dir, exist_ok=True)

    def _load_index(self) -> None:
        """Load a previously-saved FAISS index + metadata from disk."""
        import faiss

        if (
            os.path.exists(settings.FAISS_INDEX_PATH)
            and os.path.exists(settings.METADATA_PATH)
        ):
            try:
                self._index = faiss.read_index(settings.FAISS_INDEX_PATH)
                with open(settings.METADATA_PATH, "r", encoding="utf-8") as f:
                    self._metadata = json.load(f)
                logger.info(
                    "Loaded FAISS index with %d vectors.", self._index.ntotal
                )
            except Exception:
                logger.exception("Failed to load FAISS index, starting fresh.")
                self._index = None
                self._metadata = []
        else:
            logger.info("No existing FAISS index found. Initializing empty index.")
            import faiss
            dim = self.embedding_dim
            self._index = faiss.IndexFlatIP(dim)
            self._metadata = []
            self._save_index()

    def _save_index(self) -> None:
        """Persist the FAISS index and metadata to disk."""
        import faiss

        if self._index is None:
            return
        self._ensure_data_dir()
        faiss.write_index(self._index, settings.FAISS_INDEX_PATH)
        with open(settings.METADATA_PATH, "w", encoding="utf-8") as f:
            json.dump(self._metadata, f, indent=2, default=str)
        logger.info("Saved FAISS index with %d vectors.", self._index.ntotal)

    # ------------------------------------------------------------------
    # Document ingestion
    # ------------------------------------------------------------------

    def add_document(
        self,
        content: str,
        metadata: Dict[str, Any],
    ) -> int:
        """Chunk *content*, embed it, and add to the FAISS index.

        Returns the number of chunks added.
        """
        chunks = self._splitter.split_text(content)
        if not chunks:
            logger.warning("No chunks produced for document: %s", metadata)
            return 0

        return self._embed_and_store(chunks, metadata)

    def add_chunks(
        self,
        chunks: List[str],
        metadata: Dict[str, Any],
    ) -> int:
        """Embed pre-chunked text and add to the FAISS index.

        Use this when an external chunker (e.g. MarkdownChunker) has
        already split the document.

        Returns the number of chunks added.
        """
        if not chunks:
            logger.warning("No chunks provided for document: %s", metadata)
            return 0

        return self._embed_and_store(chunks, metadata)

    def _embed_and_store(
        self,
        chunks: List[str],
        metadata: Dict[str, Any],
    ) -> int:
        """Shared embedding + storage logic."""
        import faiss

        embeddings = self.model.encode(chunks, normalize_embeddings=True)
        embeddings = np.array(embeddings, dtype="float32")

        # Initialise the index on first call
        if self._index is None:
            dim = embeddings.shape[1]
            self._index = faiss.IndexFlatIP(dim)  # inner-product (cosine w/ normalised vecs)
            logger.info("Created new FAISS IndexFlatIP with dim=%d.", dim)

        self._index.add(embeddings)

        # Store per-chunk metadata
        for i, chunk in enumerate(chunks):
            self._metadata.append(
                {
                    **metadata,
                    "chunk_index": i,
                    "chunk_text": chunk,
                }
            )

        self._save_index()
        logger.info(
            "Added %d chunks for document '%s'.",
            len(chunks),
            metadata.get("filename", "unknown"),
        )
        return len(chunks)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self, query: str, top_k: int | None = None
    ) -> List[Dict[str, Any]]:
        """Return the *top_k* most relevant chunks for *query*."""
        if self._index is None or self._index.ntotal == 0:
            logger.warning("Search called but FAISS index is empty.")
            return []

        k = top_k or settings.TOP_K_RESULTS
        query_vec = self.model.encode([query], normalize_embeddings=True)
        query_vec = np.array(query_vec, dtype="float32")

        distances, indices = self._index.search(query_vec, min(k, self._index.ntotal))

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:
                continue
            result = {**self._metadata[idx], "score": float(dist)}
            results.append(result)

        return results

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def get_all_metadata(self) -> List[Dict[str, Any]]:
        """Return the full metadata store (read-only access).

        Used by BM25 and other strategies that need the corpus text.
        """
        return self._metadata

    def get_index_stats(self) -> Dict[str, Any]:
        return {
            "total_vectors": self._index.ntotal if self._index else 0,
            "total_documents": len(
                set(m.get("document_id", -1) for m in self._metadata)
            ),
            "embedding_model": settings.EMBEDDING_MODEL_NAME,
        }

    def clear_index(self) -> None:
        """Remove all data from the index."""
        self._index = None
        self._metadata = []
        for path in (settings.FAISS_INDEX_PATH, settings.METADATA_PATH):
            if os.path.exists(path):
                os.remove(path)
        logger.info("FAISS index cleared.")


# Singleton instance — shared across the application
embedding_service = EmbeddingService()
