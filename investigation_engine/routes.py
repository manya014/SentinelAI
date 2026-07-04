from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any

from core.database import get_db
from investigation_engine.models import Investigation
from investigation_engine.schemas import InvestigationResponse
from investigation_engine.orchestrator import orchestrator
from incident_service.models import Incident

router = APIRouter(prefix="/investigations", tags=["investigations"])

@router.post("/{incident_id}/start", response_model=InvestigationResponse, status_code=202)
def start_investigation(
    incident_id: int, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start an autonomous investigation for an incident.
    Returns the investigation ID immediately and runs in the background.
    """
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
        
    # Check if investigation already exists
    existing = db.query(Investigation).filter(Investigation.incident_id == incident_id).first()
    if existing and existing.status not in ["FAILED"]:
        return existing
        
    # Create new investigation
    inv = Investigation(incident_id=incident_id, status="PENDING")
    db.add(inv)
    db.commit()
    db.refresh(inv)
    
    # Run in background
    background_tasks.add_task(orchestrator.run_investigation, inv.id)
    
    return inv

@router.get("/{investigation_id}", response_model=InvestigationResponse)
def get_investigation(investigation_id: int, db: Session = Depends(get_db)):
    """
    Get the status and partial/full results of an investigation.
    """
    inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return inv

@router.get("/incident/{incident_id}", response_model=InvestigationResponse)
def get_investigation_by_incident(incident_id: int, db: Session = Depends(get_db)):
    """
    Get the investigation associated with an incident.
    """
    inv = db.query(Investigation).filter(Investigation.incident_id == incident_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found for this incident")
    return inv
