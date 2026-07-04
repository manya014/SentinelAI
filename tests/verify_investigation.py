import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from main import app
from core.database import SessionLocal, engine, Base
import incident_service.models as inc_models
import investigation_engine.models as inv_models

client = TestClient(app)

def setup_db():
    print("Setting up test database...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Check if incident exists, if not create one
    if not db.query(inc_models.Incident).first():
        new_inc = inc_models.Incident(
            title="Payment API HTTP 500 errors",
            description="Elevated HTTP 500 error rates on the /api/v1/payments endpoints at 2026-07-04 14:00.",
            severity="high",
            service="Payment API",
            status="open"
        )
        db.add(new_inc)
        db.commit()
    
    # Also ensure KB data exists
    client.post("/api/v1/knowledge/ingest-sample-data")
    db.close()

def run_test():
    setup_db()
    
    db = SessionLocal()
    incident = db.query(inc_models.Incident).first()
    db.close()
    
    print(f"\n1. Starting investigation for Incident {incident.id}...")
    response = client.post(f"/api/v1/investigations/{incident.id}/start")
    assert response.status_code == 202
    
    data = response.json()
    inv_id = data["id"]
    print(f"Investigation {inv_id} started. Status: {data['status']}")
    
    print("\n2. Polling for completion (timeout ~60s)...")
    max_retries = 30
    for i in range(max_retries):
        time.sleep(2)
        r = client.get(f"/api/v1/investigations/{inv_id}")
        assert r.status_code == 200
        status_data = r.json()
        status = status_data["status"]
        
        print(f"[{i*2}s] Status: {status}")
        
        if status in ["COMPLETED", "FAILED"]:
            break
            
    print("\n3. Investigation Finished.")
    r = client.get(f"/api/v1/investigations/{inv_id}")
    final_data = r.json()
    
    print("\n--- EXECUTIVE SUMMARY ---")
    if final_data.get("report_json"):
        print(final_data["report_json"]["executive_summary"])
    
    print("\n--- TIMELINE ---")
    if final_data.get("timeline_data"):
        for ev in final_data["timeline_data"]["events"]:
            print(f"[{ev['timestamp']}] {ev['description']}")
            
    print("\n--- ROOT CAUSE ---")
    if final_data.get("root_cause_data"):
        print(final_data["root_cause_data"]["root_cause"])
        
    print("\n--- EXECUTION TIMES ---")
    print(final_data.get("execution_times"))
    
    print("\nTest passed if reached here without errors and status is COMPLETED.")

if __name__ == "__main__":
    run_test()
