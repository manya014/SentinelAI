import logging
from typing import Dict, Any
from datetime import datetime

from investigation_engine.base_stage import InvestigationStage
from investigation_engine.schemas import ReportJSON

logger = logging.getLogger(__name__)

class ReportGenerator(InvestigationStage):
    """
    Assembles the outputs from all previous stages into a structured JSON report
    and a beautifully formatted Markdown report. Performs no reasoning.
    """

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Generating report for incident {incident.id}")
        
        timeline_data = context.get("timeline_data", {})
        rca_data = context.get("root_cause_data", {})
        rec_data = context.get("recommendation_data", {})
        conf_data = context.get("confidence_data", {})
        evidence = context.get("evidence", [])
        
        # Build structured JSON object
        report_json = ReportJSON(
            executive_summary=f"Investigation into {incident.title} (Severity: {incident.severity}). "
                              f"Root cause identified as: {rca_data.get('root_cause', 'Unknown')}.",
            incident_overview={
                "id": incident.id,
                "title": incident.title,
                "severity": incident.severity,
                "status": incident.status,
                "description": incident.description,
                "created_at": str(incident.created_at) if hasattr(incident, 'created_at') else None
            },
            affected_services=incident.service,
            business_impact=rca_data.get("business_impact", "Unknown"),
            timeline=timeline_data.get("events", []),
            root_cause=rca_data.get("root_cause", "Unknown"),
            reasoning=rca_data.get("detailed_reasoning", "No reasoning provided."),
            supporting_evidence=rca_data.get("supporting_evidence_references", []),
            immediate_actions=rec_data.get("immediate_actions", []),
            temporary_mitigations=rec_data.get("temporary_mitigations", []),
            long_term_recommendations=rec_data.get("long_term_fixes", []),
            preventive_measures=rec_data.get("preventive_measures", []),
            confidence_score=conf_data.get("score", 0.0),
            confidence_explanation=conf_data.get("explanation", ""),
            references=[e.get("filename") for e in evidence]
        )
        
        # Build Markdown report
        md = f"# Incident Investigation Report: {incident.title}\n\n"
        md += f"**Severity:** {incident.severity} | **Service:** {incident.service} | **Date:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n\n"
        
        md += "## Executive Summary\n"
        md += f"{report_json.executive_summary}\n\n"
        md += f"**Business Impact:** {report_json.business_impact}\n\n"
        
        md += "## Timeline\n"
        for ev in report_json.timeline:
            ts = ev.timestamp if ev.timestamp else "Unknown Time"
            md += f"- **[{ts}]** {ev.description} *(Source: {ev.source})*\n"
        md += "\n"
        
        md += "## Root Cause Analysis\n"
        md += f"**Root Cause:** {report_json.root_cause}\n\n"
        md += f"**Reasoning:**\n{report_json.reasoning}\n\n"
        
        if rca_data.get("contributing_factors"):
            md += "**Contributing Factors:**\n"
            for cf in rca_data.get("contributing_factors", []):
                md += f"- {cf}\n"
            md += "\n"
            
        md += "## Recommendations\n"
        md += "### Immediate Actions & Mitigations\n"
        for item in report_json.immediate_actions + report_json.temporary_mitigations:
            md += f"- {item}\n"
        md += "\n"
        
        md += "### Long-Term Fixes & Preventive Measures\n"
        for item in report_json.long_term_recommendations + report_json.preventive_measures:
            md += f"- {item}\n"
        md += "\n"
        
        md += "## Investigation Confidence\n"
        md += f"**Score:** {report_json.confidence_score}/100\n\n"
        md += f"**Explanation:** {report_json.confidence_explanation}\n\n"
        
        md += "## References\n"
        for ref in set(report_json.references):
            md += f"- {ref}\n"
            
        return {
            "report_json": report_json.model_dump(),
            "report_markdown": md
        }
