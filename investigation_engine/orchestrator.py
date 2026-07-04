import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Type

from sqlalchemy.orm import Session

from core.database import SessionLocal
from incident_service.models import Incident
from investigation_engine.models import Investigation
from investigation_engine.schemas import InvestigationStatus
from investigation_engine.base_stage import InvestigationStage

from investigation_engine.stages.evidence_collector import EvidenceCollector
from investigation_engine.stages.timeline_reconstructor import TimelineReconstructor
from investigation_engine.stages.root_cause_analyzer import RootCauseAnalyzer
from investigation_engine.stages.recommendation_generator import RecommendationGenerator
from investigation_engine.stages.confidence_evaluator import ConfidenceEvaluator
from investigation_engine.stages.report_generator import ReportGenerator

logger = logging.getLogger(__name__)

class InvestigationOrchestrator:
    """
    Coordinates the autonomous investigation workflow.
    Executes stages sequentially and persists state to the database.
    Does NOT contain business logic itself.
    """

    def __init__(self):
        # Define the sequential pipeline
        self.pipeline: List[tuple[InvestigationStatus, Type[InvestigationStage]]] = [
            (InvestigationStatus.COLLECTING_EVIDENCE, EvidenceCollector),
            (InvestigationStatus.BUILDING_TIMELINE, TimelineReconstructor),
            (InvestigationStatus.ANALYZING_ROOT_CAUSE, RootCauseAnalyzer),
            (InvestigationStatus.GENERATING_RECOMMENDATIONS, RecommendationGenerator),
            (InvestigationStatus.EVALUATING_CONFIDENCE, ConfidenceEvaluator),
            (InvestigationStatus.GENERATING_REPORT, ReportGenerator),
        ]

    async def run_investigation(self, investigation_id: int):
        """
        Executes the full pipeline for a given investigation ID.
        Designed to be run in a background task.
        """
        db: Session = SessionLocal()
        
        investigation = db.query(Investigation).filter(Investigation.id == investigation_id).first()
        if not investigation:
            logger.error(f"Investigation {investigation_id} not found.")
            db.close()
            return
            
        incident = db.query(Incident).filter(Incident.id == investigation.incident_id).first()
        if not incident:
            logger.error(f"Incident {investigation.incident_id} not found.")
            investigation.status = InvestigationStatus.FAILED.value
            db.commit()
            db.close()
            return

        context: Dict[str, Any] = {}
        execution_times: Dict[str, float] = {}

        try:
            for status, stage_class in self.pipeline:
                # Update status
                investigation.status = status.value
                db.commit()
                logger.info(f"Investigation {investigation_id} entering stage: {status.value}")
                
                # Execute stage
                stage_instance = stage_class()
                start_time = time.perf_counter()
                
                stage_output = await stage_instance.execute(incident, context)
                
                elapsed = time.perf_counter() - start_time
                stage_name = stage_class.__name__
                execution_times[stage_name] = elapsed
                
                # Merge output into context
                context.update(stage_output)
                
                # Persist intermediate results
                self._persist_context(investigation, context, execution_times)
                db.commit()
                
            # Complete
            investigation.status = InvestigationStatus.COMPLETED.value
            investigation.completed_at = datetime.utcnow()
            db.commit()
            logger.info(f"Investigation {investigation_id} completed successfully.")
            
        except Exception as e:
            logger.exception(f"Investigation {investigation_id} failed during {investigation.status}")
            investigation.status = InvestigationStatus.FAILED.value
            db.commit()
            
        finally:
            db.close()

    def _persist_context(self, investigation: Investigation, context: Dict[str, Any], exec_times: Dict[str, float]):
        """Maps context keys to DB columns."""
        investigation.execution_times = exec_times
        if "evidence" in context:
            # We don't save full evidence chunks to DB to save space, but we save metrics
            pass
        if "retrieval_metrics" in context:
            investigation.retrieval_metrics = context["retrieval_metrics"]
        if "timeline_data" in context:
            investigation.timeline_data = context["timeline_data"]
        if "root_cause_data" in context:
            investigation.root_cause_data = context["root_cause_data"]
        if "recommendation_data" in context:
            investigation.recommendation_data = context["recommendation_data"]
        if "confidence_data" in context:
            investigation.confidence_data = context["confidence_data"]
        if "report_json" in context:
            investigation.report_json = context["report_json"]
        if "report_markdown" in context:
            investigation.report_markdown = context["report_markdown"]

orchestrator = InvestigationOrchestrator()
