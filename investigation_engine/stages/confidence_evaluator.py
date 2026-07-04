import logging
from typing import Dict, Any

from investigation_engine.base_stage import InvestigationStage
from investigation_engine.schemas import ConfidenceOutput

logger = logging.getLogger(__name__)

class ConfidenceEvaluator(InvestigationStage):
    """
    Evaluates confidence of the investigation.
    Computes a score based on evidence quality and count, without relying solely on the LLM.
    """

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Evaluating confidence for incident {incident.id}")
        
        evidence = context.get("evidence", [])
        retrieval_metrics = context.get("retrieval_metrics", {})
        
        num_docs = len(evidence)
        
        # Calculate average retrieval score if available (final_score from Hybrid/Semantic)
        scores = [e.get("final_score", 0.0) for e in evidence if e.get("final_score") is not None]
        avg_score = sum(scores) / len(scores) if scores else 0.0
        
        # Base confidence calculation
        # Max score is 100.
        score = 0.0
        
        if num_docs == 0:
            score = 10.0
            explanation = "Extremely low confidence. No relevant evidence was found in the knowledge base."
        elif num_docs < 3:
            score = 40.0 + (avg_score * 10)  # Max out around 50-60 if few docs
            explanation = f"Low to medium confidence. Only {num_docs} piece(s) of evidence found."
        else:
            score = 70.0 + (min(avg_score, 1.0) * 30) # Max out around 100
            explanation = f"High confidence. Found {num_docs} highly relevant pieces of evidence."
            
        score = min(score, 100.0)
        
        output = ConfidenceOutput(
            score=round(score, 2),
            explanation=explanation,
            evidence_statistics={
                "document_count": num_docs,
                "average_retrieval_score": round(avg_score, 4)
            },
            reasoning_quality_indicators={
                "sufficient_evidence": num_docs >= 3,
                "high_relevance": avg_score > 0.5
            }
        )
        
        return {"confidence_data": output.model_dump()}
