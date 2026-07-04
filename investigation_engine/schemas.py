from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

class InvestigationStatus(str, Enum):
    PENDING = "PENDING"
    COLLECTING_EVIDENCE = "COLLECTING_EVIDENCE"
    BUILDING_TIMELINE = "BUILDING_TIMELINE"
    ANALYZING_ROOT_CAUSE = "ANALYZING_ROOT_CAUSE"
    GENERATING_RECOMMENDATIONS = "GENERATING_RECOMMENDATIONS"
    EVALUATING_CONFIDENCE = "EVALUATING_CONFIDENCE"
    GENERATING_REPORT = "GENERATING_REPORT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class TimelineEvent(BaseModel):
    timestamp: Optional[str] = Field(description="Extracted timestamp, if available")
    description: str = Field(description="Description of the event")
    source: str = Field(description="Source document/log")

class TimelineOutput(BaseModel):
    events: List[TimelineEvent] = Field(default_factory=list)
    summary: str = Field(description="LLM summary of the timeline")

class RootCauseOutput(BaseModel):
    root_cause: str = Field(description="Likely root cause")
    detailed_reasoning: str = Field(description="Detailed reasoning")
    contributing_factors: List[str] = Field(default_factory=list)
    business_impact: str = Field(description="Business impact")
    supporting_evidence_references: List[str] = Field(default_factory=list)

class RecommendationOutput(BaseModel):
    immediate_actions: List[str] = Field(default_factory=list)
    temporary_mitigations: List[str] = Field(default_factory=list)
    long_term_fixes: List[str] = Field(default_factory=list)
    preventive_measures: List[str] = Field(default_factory=list)
    operational_improvements: List[str] = Field(default_factory=list)

class ConfidenceOutput(BaseModel):
    score: float = Field(description="Confidence score (0-100)")
    explanation: str = Field(description="Explanation of the confidence score")
    evidence_statistics: Dict[str, Any] = Field(default_factory=dict)
    reasoning_quality_indicators: Dict[str, Any] = Field(default_factory=dict)

class ReportJSON(BaseModel):
    executive_summary: str
    incident_overview: Dict[str, Any]
    affected_services: str
    business_impact: str
    timeline: List[TimelineEvent]
    root_cause: str
    reasoning: str
    supporting_evidence: List[str]
    immediate_actions: List[str]
    temporary_mitigations: List[str]
    long_term_recommendations: List[str]
    preventive_measures: List[str]
    confidence_score: float
    confidence_explanation: str
    references: List[str]

class InvestigationResponse(BaseModel):
    id: int
    incident_id: int
    status: InvestigationStatus
    started_at: datetime
    completed_at: Optional[datetime]
    
    execution_times: Optional[Dict[str, float]]
    retrieval_metrics: Optional[Dict[str, Any]]
    
    # Partial results
    timeline_data: Optional[TimelineOutput]
    root_cause_data: Optional[RootCauseOutput]
    recommendation_data: Optional[RecommendationOutput]
    confidence_data: Optional[ConfidenceOutput]
    
    # Final reports
    report_json: Optional[ReportJSON]
    report_markdown: Optional[str]
    
    class Config:
        from_attributes = True
