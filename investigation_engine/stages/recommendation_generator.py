import logging
from typing import Dict, Any

from investigation_engine.base_stage import InvestigationStage
from investigation_engine.schemas import RecommendationOutput
from investigation_engine.utils import parse_llm_json
from ai_service.llm_client import get_llm, call_llm

logger = logging.getLogger(__name__)

class RecommendationGenerator(InvestigationStage):
    """
    Uses the Groq LLM to generate recommendations based on the Root Cause Analysis.
    Outputs structured JSON.
    """

    def __init__(self):
        self._llm = get_llm()

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Generating recommendations for incident {incident.id}")
        
        rca_data = context.get("root_cause_data", {})
        
        system_prompt = (
            "You are an expert Site Reliability Engineer (SRE). Based on the incident and root cause analysis provided, "
            "generate a comprehensive set of recommendations. "
            "You MUST output your response strictly as valid JSON matching the following schema. Do not output any markdown formatting other than the JSON block.\n\n"
            "Schema:\n"
            "{\n"
            '  "immediate_actions": ["Action 1", "Action 2"],\n'
            '  "temporary_mitigations": ["Mitigation 1"],\n'
            '  "long_term_fixes": ["Fix 1"],\n'
            '  "preventive_measures": ["Measure 1"],\n'
            '  "operational_improvements": ["Improvement 1"]\n'
            "}"
        )
        
        user_prompt = (
            f"Incident: {incident.title}\n"
            f"Description: {incident.description}\n\n"
            f"Root Cause: {rca_data.get('root_cause')}\n"
            f"Detailed Reasoning: {rca_data.get('detailed_reasoning')}\n"
            f"Contributing Factors: {rca_data.get('contributing_factors')}\n\n"
            "Generate actionable recommendations to resolve the issue and prevent recurrence."
        )

        try:
            llm_response = call_llm(system_prompt, user_prompt, llm=self._llm)
            if not llm_response:
                raise ValueError("LLM returned empty response")
                
            rec_output = parse_llm_json(llm_response, RecommendationOutput)
            return {"recommendation_data": rec_output.model_dump()}
            
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return {
                "recommendation_data": {
                    "immediate_actions": ["Analysis failed or LLM unavailable"],
                    "temporary_mitigations": [],
                    "long_term_fixes": [],
                    "preventive_measures": [],
                    "operational_improvements": []
                }
            }
