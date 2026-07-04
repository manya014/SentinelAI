import logging
from typing import Dict, Any

from retrieval_service.service import retrieval_service
from retrieval_service.schemas import RetrievalRequest, StrategyName
from investigation_engine.base_stage import InvestigationStage

logger = logging.getLogger(__name__)

class EvidenceCollector(InvestigationStage):
    """
    Collects evidence from the knowledge base using the Hybrid Retrieval Service.
    No LLM calls are made here.
    """

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Collecting evidence for incident {incident.id}: {incident.title}")
        
        # Construct search query from incident
        search_query = f"{incident.title} {incident.description}"
        
        request = RetrievalRequest(
            query=search_query,
            strategy=StrategyName.HYBRID,
            top_k=5
        )
        
        # Synchronous retrieve call, wrap in async if it was a heavy I/O, but it's fine for now
        results = retrieval_service.retrieve(request)
        
        evidence_list = []
        for r in results:
            evidence_list.append({
                "filename": r.filename,
                "section": r.section,
                "chunk_text": r.chunk_text,
                "retrieval_method": r.retrieval_method,
                "final_score": r.final_score
            })
            
        logger.info(f"Retrieved {len(evidence_list)} evidence chunks.")
        
        return {
            "evidence": evidence_list,
            "retrieval_metrics": {
                "num_chunks_retrieved": len(evidence_list),
                "strategy_used": "hybrid"
            }
        }
