
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Literal

from app.database import get_db
from app.models import (
    Incident,
    IncidentEvent,
    MonitoringEvent,
    IncidentAudit,
    IncidentPriorityAudit
)

router = APIRouter(prefix="/incidents", tags=["SMAX Simulator"])


@router.get("/")
def list_incidents(db: Session = Depends(get_db)):
    return db.query(Incident).order_by(
        Incident.id.desc()
    ).all()


@router.get("/{incident_number}")
def get_incident(
    incident_number: str,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.incident_number == incident_number
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    return incident


@router.get("/{incident_number}/events")
def get_incident_events(
    incident_number: str,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.incident_number == incident_number
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    events = (
        db.query(MonitoringEvent)
        .join(
            IncidentEvent,
            MonitoringEvent.id == IncidentEvent.event_id
        )
        .filter(IncidentEvent.incident_id == incident.id)
        .order_by(MonitoringEvent.created_at.asc())
        .all()
    )

    return {
        "incident_number": incident.incident_number,
        "total_events": len(events),
        "events": events
    }

@router.get("/{incident_number}/history")
def get_incident_history(
    incident_number: str,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.incident_number == incident_number
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    history = db.query(IncidentAudit).filter(
        IncidentAudit.incident_id == incident.id
    ).order_by(
        IncidentAudit.created_at.asc(),
        IncidentAudit.id.asc()
    ).all()

    return {
        "incident_number": incident.incident_number,
        "current_status": incident.status,
        "total_changes": len(history),
        "history": history
    }
@router.get("/{incident_number}/priority-history")
def get_incident_priority_history(
    incident_number: str,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.incident_number == incident_number
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    history = db.query(IncidentPriorityAudit).filter(
        IncidentPriorityAudit.incident_id == incident.id
    ).order_by(
        IncidentPriorityAudit.created_at.asc(),
        IncidentPriorityAudit.id.asc()
    ).all()

    return {
        "incident_number": incident.incident_number,
        "current_priority": incident.severity,
        "total_changes": len(history),
        "history": history
    }



class IncidentStatusUpdate(BaseModel):
    status: Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]

ALLOWED_TRANSITIONS = {
    "OPEN": ["IN_PROGRESS"],
    "IN_PROGRESS": ["RESOLVED"],
    "RESOLVED": ["CLOSED", "IN_PROGRESS"],
    "CLOSED": []
}




@router.patch("/{incident_number}/status")
def update_incident_status(
    incident_number: str,
    update: IncidentStatusUpdate,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.incident_number == incident_number
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found."
        )

    old_status = incident.status
    new_status = update.status

    if old_status == new_status:
        return {
            "message": "Incident already has this status.",
            "incident_number": incident.incident_number,
            "status": incident.status
        }

    if new_status not in ALLOWED_TRANSITIONS.get(old_status, []):
        raise HTTPException(
            status_code=409,
            detail={
            "message": "Invalid incident status transition.",
            "current_status": old_status,
            "requested_status": new_status,
            "allowed_transitions": ALLOWED_TRANSITIONS.get(old_status, [])
        }
    )



    audit = IncidentAudit(
        incident_id=incident.id,
        old_status=old_status,
        new_status=new_status,
        changed_by="API"
    )

    incident.status = new_status

    db.add(audit)

    try:
        db.commit()
        db.refresh(incident)
        db.refresh(audit)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update incident and record audit."
        )

    return {
        "message": "Incident status updated and audit recorded.",
        "incident_number": incident.incident_number,
        "old_status": old_status,
        "new_status": incident.status,
        "audit_id": audit.id
    }
