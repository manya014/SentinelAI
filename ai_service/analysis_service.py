import logging
import re
from typing import List, Optional, Dict, Any

from sqlalchemy.orm import Session

from core.config import settings
from incident_service.models import Incident
from knowledge_base_service.embedding_service import embedding_service
from .llm_client import get_llm, call_llm, SYSTEM_PROMPT, QUERY_SYSTEM_PROMPT
from .schemas import (
    AnalysisResponse,
    RelevantDocument,
    QueryResponse,
)

logger = logging.getLogger(__name__)


class AnalysisService:
    """RAG orchestrator — ties incidents, knowledge base, and LLM together."""

    def __init__(self, db: Session):
        self.db = db
        self._llm = get_llm()

    # ------------------------------------------------------------------
    # Incident Analysis (full RAG pipeline)
    # ------------------------------------------------------------------

    def analyze_incident(
        self,
        incident_id: int,
        additional_context: Optional[str] = None,
        top_k: int = 3,
    ) -> Optional[AnalysisResponse]:
        """Run the full RAG pipeline for an incident."""

        # 1. Fetch the incident
        incident = (
            self.db.query(Incident)
            .filter(Incident.id == incident_id)
            .first()
        )
        if incident is None:
            return None

        # 2. Build a search query from the incident
        search_query = f"{incident.title} {incident.description}"
        if additional_context:
            search_query += f" {additional_context}"

        # 3. Retrieve relevant knowledge
        raw_results = embedding_service.search(search_query, top_k=top_k)
        relevant_docs = [
            RelevantDocument(
                filename=r.get("filename", "unknown"),
                section=r.get("section"),
                chunk_text=r.get("chunk_text", ""),
                score=r.get("score", 0.0),
            )
            for r in raw_results
        ]

        # 4. Build the user prompt
        context_block = self._format_context(raw_results)
        user_prompt = self._build_incident_prompt(
            incident, context_block, additional_context
        )

        # 5. Call LLM
        llm_response = call_llm(SYSTEM_PROMPT, user_prompt, llm=self._llm)

        if llm_response is None:
            # No LLM available — return what we can
            return AnalysisResponse(
                incident_id=incident.id,
                incident_title=incident.title,
                analysis="AI analysis unavailable — GROQ_API_KEY not configured.",
                root_cause_hypothesis="Unable to determine without LLM.",
                remediation_steps=["Configure GROQ_API_KEY in .env to enable AI analysis."],
                confidence="low",
                relevant_documents=relevant_docs,
                model_used="none",
            )

        # 6. Parse structured response
        parsed = self._parse_llm_response(llm_response)

        return AnalysisResponse(
            incident_id=incident.id,
            incident_title=incident.title,
            analysis=parsed.get("analysis", llm_response),
            root_cause_hypothesis=parsed.get("root_cause", "See analysis."),
            remediation_steps=parsed.get("remediation_steps", []),
            confidence=parsed.get("confidence", "medium"),
            relevant_documents=relevant_docs,
            model_used=settings.GROQ_MODEL_NAME,
        )

    # ------------------------------------------------------------------
    # Freeform Query
    # ------------------------------------------------------------------

    def query_knowledge(
        self,
        question: str,
        top_k: int = 3,
    ) -> QueryResponse:
        """Answer a freeform question using the knowledge base + LLM."""

        raw_results = embedding_service.search(question, top_k=top_k)
        relevant_docs = [
            RelevantDocument(
                filename=r.get("filename", "unknown"),
                section=r.get("section"),
                chunk_text=r.get("chunk_text", ""),
                score=r.get("score", 0.0),
            )
            for r in raw_results
        ]

        context_block = self._format_context(raw_results)
        user_prompt = (
            f"Knowledge Base Context:\n{context_block}\n\n"
            f"Question: {question}"
        )

        llm_response = call_llm(QUERY_SYSTEM_PROMPT, user_prompt, llm=self._llm)

        return QueryResponse(
            question=question,
            answer=llm_response or "AI analysis unavailable — GROQ_API_KEY not configured.",
            relevant_documents=relevant_docs,
            model_used=settings.GROQ_MODEL_NAME if llm_response else "none",
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _format_context(results: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks into a readable context block."""
        if not results:
            return "No relevant documents found in the knowledge base."

        parts = []
        for i, r in enumerate(results, 1):
            source = r.get("filename", "unknown")
            section = r.get("section", "")
            score = r.get("score", 0.0)
            text = r.get("chunk_text", "")
            header = f"[Source {i}: {source}"
            if section:
                header += f" / {section}"
            header += f" | relevance: {score:.2f}]"
            parts.append(f"{header}\n{text}")
        return "\n\n".join(parts)

    @staticmethod
    def _build_incident_prompt(
        incident: Incident,
        context: str,
        additional_context: Optional[str],
    ) -> str:
        prompt = (
            f"INCIDENT DETAILS:\n"
            f"Title: {incident.title}\n"
            f"Service: {incident.service}\n"
            f"Severity: {incident.severity}\n"
            f"Status: {incident.status}\n"
            f"Description: {incident.description}\n"
        )
        if additional_context:
            prompt += f"Additional Context: {additional_context}\n"
        prompt += f"\nKNOWLEDGE BASE CONTEXT:\n{context}"
        return prompt

    @staticmethod
    def _parse_llm_response(text: str) -> Dict[str, Any]:
        """Best-effort extraction of structured fields from the LLM output."""
        result: Dict[str, Any] = {}

        # Root cause
        rc_match = re.search(
            r"ROOT_CAUSE:\s*(.+?)(?=\nREMEDIATION_STEPS:|\nCONFIDENCE:|\nANALYSIS:|\Z)",
            text,
            re.DOTALL,
        )
        if rc_match:
            result["root_cause"] = rc_match.group(1).strip()

        # Remediation steps
        rs_match = re.search(
            r"REMEDIATION_STEPS:\s*(.+?)(?=\nCONFIDENCE:|\nANALYSIS:|\Z)",
            text,
            re.DOTALL,
        )
        if rs_match:
            steps_text = rs_match.group(1).strip()
            steps = [
                s.strip().lstrip("- ").strip()
                for s in steps_text.split("\n")
                if s.strip()
            ]
            result["remediation_steps"] = steps

        # Confidence
        conf_match = re.search(r"CONFIDENCE:\s*(high|medium|low)", text, re.IGNORECASE)
        if conf_match:
            result["confidence"] = conf_match.group(1).lower()

        # Analysis
        an_match = re.search(r"ANALYSIS:\s*(.+)", text, re.DOTALL)
        if an_match:
            result["analysis"] = an_match.group(1).strip()

        return result
