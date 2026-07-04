from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from core.database import get_db
from .schemas import IncidentCreate, IncidentUpdate, IncidentResponse
from .service import IncidentService

router = APIRouter(prefix="/incidents", tags=["incidents"])

def get_incident_service(db: Session = Depends(get_db)) -> IncidentService:
    return IncidentService(db)

@router.post("/", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(
    incident: IncidentCreate,
    service: IncidentService = Depends(get_incident_service)
):
    return service.create_incident(incident)

@router.get("/", response_model=List[IncidentResponse])
def get_incidents(
    skip: int = 0,
    limit: int = 100,
    service: IncidentService = Depends(get_incident_service)
):
    return service.get_incidents(skip=skip, limit=limit)

@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    service: IncidentService = Depends(get_incident_service)
):
    incident = service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return incident

@router.put("/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: int,
    incident_in: IncidentUpdate,
    service: IncidentService = Depends(get_incident_service)
):
    incident = service.update_incident(incident_id, incident_in)
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return incident

@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(
    incident_id: int,
    service: IncidentService = Depends(get_incident_service)
):
    success = service.delete_incident(incident_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
