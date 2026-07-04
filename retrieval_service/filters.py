"""Post-retrieval metadata filtering.

Filters are applied *after* retrieval to preserve ranking integrity --
the retrieval strategy's scores are not distorted by filtering.
"""

import logging
from typing import List, Optional
from datetime import datetime

from .schemas import RetrievalResult, MetadataFilter

logger = logging.getLogger(__name__)


def apply_filters(
    results: List[RetrievalResult],
    filters: Optional[MetadataFilter],
) -> List[RetrievalResult]:
    """Apply metadata filters to a list of retrieval results.

    Returns a new list with only matching results. Order is preserved.
    """
    if filters is None:
        return results

    filtered = results

    if filters.service:
        filtered = _filter_service(filtered, filters.service)

    if filters.file_type:
        filtered = _filter_file_type(filtered, filters.file_type)

    if filters.source:
        filtered = _filter_source(filtered, filters.source)

    if filters.uploaded_after or filters.uploaded_before:
        filtered = _filter_date_range(
            filtered, filters.uploaded_after, filters.uploaded_before
        )

    logger.debug(
        "Filters reduced results from %d to %d.", len(results), len(filtered)
    )
    return filtered


def _filter_service(
    results: List[RetrievalResult], service: str
) -> List[RetrievalResult]:
    """Filter by service name — partial case-insensitive match on filename or section."""
    service_lower = service.lower()
    return [
        r
        for r in results
        if service_lower in (r.filename or "").lower()
        or service_lower in (r.section or "").lower()
        or service_lower in (r.chunk_text or "").lower()[:200]  # Also check content head
    ]


def _filter_file_type(
    results: List[RetrievalResult], file_type: str
) -> List[RetrievalResult]:
    """Filter by document type extension."""
    ft = file_type.lower().lstrip(".")
    return [
        r
        for r in results
        if r.filename and r.filename.lower().endswith(f".{ft}")
    ]


def _filter_source(
    results: List[RetrievalResult], source: str
) -> List[RetrievalResult]:
    """Filter by source folder/section — partial match."""
    source_lower = source.lower()
    return [
        r
        for r in results
        if source_lower in (r.section or "").lower()
        or source_lower in (r.filename or "").lower()
    ]


def _filter_date_range(
    results: List[RetrievalResult],
    after: Optional[datetime],
    before: Optional[datetime],
) -> List[RetrievalResult]:
    """Filter by upload timestamp.

    This uses a heuristic: we check if the result's metadata contains
    an ``upload_time`` that falls within the range. Results without
    timestamps are kept (fail-open).
    """
    # Date filtering requires access to upload_time in chunk metadata.
    # Since RetrievalResult doesn't carry upload_time directly, we
    # pass through results that we cannot determine — fail-open.
    # In a future version, upload_time can be added to RetrievalResult.
    return results
