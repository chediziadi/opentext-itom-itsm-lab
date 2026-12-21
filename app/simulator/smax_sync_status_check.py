
from app.database import SessionLocal
from app.models import Incident


db = SessionLocal()

try:
    incident = db.query(Incident).filter(
        Incident.incident_number == "INC-000084"
    ).first()

    if not incident:
        print("Incident not found.")
    else:
        print({
            "incident_number": incident.incident_number,
            "smax_sync_status": incident.smax_sync_status,
            "smax_incident_id": incident.smax_incident_id,
            "smax_sync_attempts": incident.smax_sync_attempts,
            "smax_last_error": incident.smax_last_error,
            "smax_last_synced_at": str(incident.smax_last_synced_at)
        })

finally:
    db.close()
