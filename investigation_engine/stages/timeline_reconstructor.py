import logging
import re
from typing import Dict, Any, List
from datetime import datetime

from investigation_engine.base_stage import InvestigationStage
from investigation_engine.schemas import TimelineEvent, TimelineOutput
from ai_service.llm_client import get_llm, call_llm

logger = logging.getLogger(__name__)

class TimelineReconstructor(InvestigationStage):
    """
    Builds a timeline by extracting timestamps from evidence via regex.
    Sorts events chronologically.
    Optionally calls LLM to summarize the timeline.
    LLM never invents timestamps.
    """

    def __init__(self):
        self._llm = get_llm()

    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Reconstructing timeline for incident {incident.id}")
        
        evidence_list = context.get("evidence", [])
        events: List[TimelineEvent] = []
        
        # Simple regex for timestamps: HH:MM or YYYY-MM-DD HH:MM:SS
        timestamp_pattern = re.compile(r'\b(?:\d{4}-\d{2}-\d{2}[T\s])?\d{2}:\d{2}(?::\d{2})?\b')
        
        # Extract from incident description
        incident_matches = timestamp_pattern.finditer(incident.description)
        for match in incident_matches:
            # Context around timestamp
            ts = match.group(0)
            start = max(0, match.start() - 30)
            end = min(len(incident.description), match.end() + 80)
            desc = incident.description[start:end].strip()
            events.append(TimelineEvent(timestamp=ts, description=f"...{desc}...", source="Incident Description"))

        # Extract from evidence chunks
        for item in evidence_list:
            text = item.get("chunk_text", "")
            source = item.get("filename", "Unknown")
            matches = timestamp_pattern.finditer(text)
            for match in matches:
                ts = match.group(0)
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 80)
                desc = text[start:end].strip()
                events.append(TimelineEvent(timestamp=ts, description=f"...{desc}...", source=source))

        # Remove duplicates based on timestamp and description
        unique_events = []
        seen = set()
        for e in events:
            key = f"{e.timestamp}-{e.description}"
            if key not in seen:
                seen.add(key)
                unique_events.append(e)

        # Sort chronologically by timestamp string (simple sort works for ISO formats)
        unique_events.sort(key=lambda x: x.timestamp if x.timestamp else "")

        # If no timestamps found, construct a logical sequence from incident
        if not unique_events:
            unique_events.append(TimelineEvent(
                timestamp=str(incident.created_at) if hasattr(incident, 'created_at') else None, 
                description="Incident reported", 
                source="System"
            ))

        # Summarize with LLM
        summary = "Timeline summarized automatically."
        if self._llm and unique_events:
            events_text = "\n".join([f"[{e.timestamp}] {e.source}: {e.description}" for e in unique_events])
            prompt = f"Summarize the following chronological events into a brief timeline summary. Do not invent any timestamps.\n\nEvents:\n{events_text}"
            try:
                llm_response = call_llm(
                    system_prompt="You are an expert incident investigator. Provide a concise summary of the timeline.",
                    user_prompt=prompt,
                    llm=self._llm
                )
                if llm_response:
                    summary = llm_response.strip()
            except Exception as e:
                logger.error(f"Failed to generate timeline summary: {e}")

        output = TimelineOutput(events=unique_events, summary=summary)
        
        return {
            "timeline_data": output.model_dump()
        }
