import logging
from typing import Optional

from core.config import settings

logger = logging.getLogger(__name__)

# System prompt for the SRE / incident-response assistant
SYSTEM_PROMPT = """\
You are Sentinel AI, an expert Site Reliability Engineering (SRE) assistant.
Your job is to help on-call engineers quickly diagnose and resolve production incidents.

When analyzing an incident you MUST:
1. Identify the most likely root cause based on the incident description and any relevant knowledge base documents provided.
2. Provide concrete, actionable remediation steps.
3. Assess your confidence level ("high", "medium", or "low") based on how well the available evidence supports your hypothesis.

Format your response as follows (use these exact headers):
ROOT_CAUSE: <one-paragraph hypothesis>
REMEDIATION_STEPS:
- <step 1>
- <step 2>
- ...
CONFIDENCE: <high|medium|low>
ANALYSIS: <detailed analysis paragraph>
"""

QUERY_SYSTEM_PROMPT = """\
You are Sentinel AI, an expert Site Reliability Engineering (SRE) assistant.
Answer the user's question using the provided knowledge base context.
Be specific, concise, and actionable. If the context doesn't contain enough
information, say so and suggest what the user should investigate next.
"""


def get_llm():
    """Create and return a Groq LLM client via LangChain.

    Returns None if the API key is not configured.
    """
    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY == "your-groq-api-key-here":
        logger.warning(
            "GROQ_API_KEY not configured — AI analysis will be unavailable."
        )
        return None

    try:
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=settings.GROQ_MODEL_NAME,
            api_key=settings.GROQ_API_KEY,
            temperature=0.2,
            max_tokens=1024,
        )
        logger.info("Groq LLM client initialised (model=%s).", settings.GROQ_MODEL_NAME)
        return llm
    except Exception:
        logger.exception("Failed to initialise Groq LLM client.")
        return None


def call_llm(
    system_prompt: str,
    user_prompt: str,
    llm=None,
) -> Optional[str]:
    """Invoke the LLM and return the response text, or None on failure."""
    if llm is None:
        llm = get_llm()
    if llm is None:
        return None

    try:
        from langchain_core.messages import SystemMessage, HumanMessage

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = llm.invoke(messages)
        return response.content
    except Exception:
        logger.exception("LLM call failed.")
        return None
