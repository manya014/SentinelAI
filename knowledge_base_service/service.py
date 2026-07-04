import os
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from sqlalchemy.orm import Session
from fastapi import UploadFile

from core.config import settings
from .models import KnowledgeDocument
from .embedding_service import embedding_service
from retrieval_service.chunker import markdown_chunker

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    """Business logic for document management and knowledge search."""

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # Document CRUD
    # ------------------------------------------------------------------

    def get_documents(
        self, skip: int = 0, limit: int = 100
    ) -> List[KnowledgeDocument]:
        return (
            self.db.query(KnowledgeDocument)
            .order_by(KnowledgeDocument.uploaded_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_document(self, document_id: int) -> Optional[KnowledgeDocument]:
        return (
            self.db.query(KnowledgeDocument)
            .filter(KnowledgeDocument.id == document_id)
            .first()
        )

    # ------------------------------------------------------------------
    # Upload & Embed
    # ------------------------------------------------------------------

    async def upload_document(self, file: UploadFile) -> KnowledgeDocument:
        """Read an uploaded file, store metadata in SQLite, embed its content."""
        content = await file.read()
        text = content.decode("utf-8", errors="replace")

        # Determine file type
        filename = file.filename or "unknown"
        file_type = os.path.splitext(filename)[1].lstrip(".") or "txt"

        # Persist metadata record
        db_doc = KnowledgeDocument(
            filename=filename,
            file_type=file_type,
            status="Indexing",
        )
        self.db.add(db_doc)
        self.db.commit()
        self.db.refresh(db_doc)

        # Chunk with markdown-aware chunker, then embed
        try:
            chunks = markdown_chunker.chunk_text(text)
            chunk_count = embedding_service.add_chunks(
                chunks=chunks,
                metadata={
                    "document_id": db_doc.id,
                    "filename": db_doc.filename,
                    "file_type": db_doc.file_type,
                    "upload_time": str(db_doc.uploaded_at),
                },
            )
            db_doc.status = "Complete"
            logger.info(
                "Indexed document '%s' -- %d chunks.", filename, chunk_count
            )
        except Exception:
            db_doc.status = "Failed"
            logger.exception("Failed to index document '%s'.", filename)

        self.db.commit()
        self.db.refresh(db_doc)
        return db_doc

    # ------------------------------------------------------------------
    # Semantic Search
    # ------------------------------------------------------------------

    def search_knowledge(
        self, query: str, top_k: int | None = None
    ) -> List[Dict[str, Any]]:
        """Semantic search across all indexed documents."""
        return embedding_service.search(query, top_k=top_k)

    # ------------------------------------------------------------------
    # Sample Data Ingestion
    # ------------------------------------------------------------------

    def ingest_sample_data(self) -> Dict[str, Any]:
        """Walk the sample_data/ directory and index every markdown file."""
        sample_dir = settings.SAMPLE_DATA_DIR
        if not os.path.isdir(sample_dir):
            return {"status": "error", "message": f"Directory '{sample_dir}' not found."}

        results: List[Dict[str, Any]] = []
        for root, _dirs, files in os.walk(sample_dir):
            for fname in files:
                if not fname.endswith((".md", ".txt")):
                    continue

                filepath = os.path.join(root, fname)
                with open(filepath, "r", encoding="utf-8") as f:
                    text = f.read()

                # Determine a section label from the subfolder name
                relative_dir = os.path.relpath(root, sample_dir)
                section = relative_dir if relative_dir != "." else None

                # Check if already indexed
                existing = (
                    self.db.query(KnowledgeDocument)
                    .filter(KnowledgeDocument.filename == fname)
                    .first()
                )
                if existing:
                    results.append(
                        {"filename": fname, "status": "skipped", "reason": "already exists"}
                    )
                    continue

                # Create DB record
                file_type = os.path.splitext(fname)[1].lstrip(".")
                db_doc = KnowledgeDocument(
                    filename=fname,
                    file_type=file_type,
                    status="Indexing",
                )
                self.db.add(db_doc)
                self.db.commit()
                self.db.refresh(db_doc)

                # Derive service name from filename or directory
                service_name = self._extract_service_name(fname, section)

                try:
                    chunks = markdown_chunker.chunk_text(text)
                    chunk_count = embedding_service.add_chunks(
                        chunks=chunks,
                        metadata={
                            "document_id": db_doc.id,
                            "filename": fname,
                            "file_type": file_type,
                            "section": section,
                            "service": service_name,
                            "upload_time": str(db_doc.uploaded_at),
                        },
                    )
                    db_doc.status = "Complete"
                    results.append(
                        {"filename": fname, "status": "indexed", "chunks": chunk_count}
                    )
                except Exception as exc:
                    db_doc.status = "Failed"
                    results.append(
                        {"filename": fname, "status": "failed", "error": str(exc)}
                    )
                    logger.exception("Failed to ingest '%s'.", fname)

                self.db.commit()

        return {
            "status": "ok",
            "documents_processed": len(results),
            "details": results,
            "index_stats": embedding_service.get_index_stats(),
        }

    @staticmethod
    def _extract_service_name(
        filename: str, section: str | None
    ) -> str | None:
        """Best-effort extraction of service name from filename/path."""
        # e.g. "v1_8_2_payment_api.md" -> "payment_api"
        # e.g. "payment_api_500.md" -> "payment_api"
        name = os.path.splitext(filename)[0]
        # Strip version prefixes like v1_8_2_
        import re

        name = re.sub(r"^v\d+[._]\d+[._]\d+[._]?", "", name)
        # Strip common suffixes
        for suffix in ("_500", "_errors", "_runbook"):
            if name.endswith(suffix):
                name = name[: -len(suffix)]
        return name.replace("_", " ").strip() or None
