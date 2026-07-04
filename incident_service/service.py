from sqlalchemy.orm import Session
from typing import List, Optional
from .models import Incident
from .schemas import IncidentCreate, IncidentUpdate

class IncidentService:
    def __init__(self, db: Session):
        self.db = db

    def get_incident(self, incident_id: int) -> Optional[Incident]:
        return self.db.query(Incident).filter(Incident.id == incident_id).first()

    def get_incidents(self, skip: int = 0, limit: int = 100) -> List[Incident]:
        return self.db.query(Incident).order_by(Incident.created_at.desc()).offset(skip).limit(limit).all()

    def create_incident(self, incident_in: IncidentCreate) -> Incident:
        db_incident = Incident(**incident_in.model_dump())
        self.db.add(db_incident)
        self.db.commit()
        self.db.refresh(db_incident)
        return db_incident

    def update_incident(self, incident_id: int, incident_in: IncidentUpdate) -> Optional[Incident]:
        db_incident = self.get_incident(incident_id)
        if not db_incident:
            return None
            
        update_data = incident_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_incident, field, value)
            
        self.db.commit()
        self.db.refresh(db_incident)
        return db_incident

    def delete_incident(self, incident_id: int) -> bool:
        db_incident = self.get_incident(incident_id)
        if not db_incident:
            return False
            
        self.db.delete(db_incident)
        self.db.commit()
        return True
