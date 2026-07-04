import logging
from typing import Dict, Any

from investigation_engine.base_stage import InvestigationStage
from investigation_engine.schemas import RootCauseOutput
from investigation_engine.utils import parse_llm_json
from ai_service.llm_client import get_llm, call_llm

logger = logging.getLogger(__name__)

class RootCauseAnalyzer(InvestigationStage):
    """
    Uses the Groq LLM to analyze the incident, timeline, and evidence to determine the root cause.
    Outputs structured JSON.
    """

    def __init__(self):
        self._llm = get_llm()

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Analyzing root cause for incident {incident.id}")
        
        evidence_list = context.get("evidence", [])
        timeline_data = context.get("timeline_data", {})
        
        evidence_text = ""
        for i, ev in enumerate(evidence_list):
            evidence_text += f"\n[Doc {i+1} - {ev.get('filename')}]\n{ev.get('chunk_text')}\n"
            
        timeline_events = timeline_data.get("events", [])
        timeline_text = "\n".join([f"[{e.get('timestamp')}] {e.get('description')}" for e in timeline_events])

        system_prompt = (
            "You are an expert Site Reliability Engineer (SRE) performing a Root Cause Analysis. "
            "You MUST output your response strictly as valid JSON matching the following schema. Do not output any markdown formatting other than the JSON block.\n\n"
            "Schema:\n"
            "{\n"
            '  "root_cause": "The primary cause of the incident",\n'
            '  "detailed_reasoning": "Explanation of how you determined the root cause",\n'
            '  "contributing_factors": ["Factor 1", "Factor 2"],\n'
            '  "business_impact": "Impact on users or business",\n'
            '  "supporting_evidence_references": ["Doc 1", "Doc 2"]\n'
            "}"
        )
        
        user_prompt = (
            f"Incident: {incident.title}\n"
            f"Severity: {incident.severity}\n"
            f"Description: {incident.description}\n\n"
            f"Timeline:\n{timeline_text}\n\n"
            f"Evidence Context:\n{evidence_text}\n\n"
            "Determine the root cause based ONLY on the provided context."
        )

        try:
            llm_response = call_llm(system_prompt, user_prompt, llm=self._llm)
            if not llm_response:
                raise ValueError("LLM returned empty response")
                
            rc_output = parse_llm_json(llm_response, RootCauseOutput)
            return {"root_cause_data": rc_output.model_dump()}
            
        except Exception as e:
            logger.error(f"Root cause analysis failed: {e}")
            # Fallback
            return {
                "root_cause_data": {
                    "root_cause": "Analysis failed or LLM unavailable",
                    "detailed_reasoning": str(e),
                    "contributing_factors": [],
                    "business_impact": "Unknown",
                    "supporting_evidence_references": []
                }
            }
