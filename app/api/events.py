
import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MonitoringEvent
from app.schemas import MonitoringEventCreate
from app.integration.normalizer import normalize_event
from app.security import require_roles

router = APIRouter(
    prefix="/events",
    tags=["Monitoring Events"]
)


@router.post("/")
def receive_event(
    event: MonitoringEventCreate,
    db: Session = Depends(get_db),
    current_role: str = Depends(
        require_roles("ADMIN", "MONITORING")
    )
):
    # NORMALIZE EVENT DATA
    try:
        normalized = normalize_event({
            "source": event.source,
            "node": event.node,
            "event_type": event.event_type,
            "severity": event.severity,
            "message": event.message
        })

    except (ValueError, AttributeError, TypeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    # DUPLICATE DETECTION WINDOW
    duplicate_window = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)

    # GENERATE NORMALIZED FINGERPRINT DATA
    normalized_message = normalized["message"].lower()

    fingerprint_data = (
        f"{normalized['source']}:"
        f"{normalized['node'].lower()}:"
        f"{normalized['event_type']}:"
        f"{normalized['severity']}:"
        f"{normalized_message}"
    )

    # GENERATE SHA-256 FINGERPRINT
    fingerprint = hashlib.sha256(
        fingerprint_data.encode("utf-8")
    ).hexdigest()

    # FINGERPRINT-BASED DUPLICATE DETECTION
    existing_event = db.query(MonitoringEvent).filter(
        MonitoringEvent.fingerprint == fingerprint,
        MonitoringEvent.created_at >= duplicate_window
    ).first()

    if existing_event:
        raise HTTPException(
            status_code=409,
            detail="Duplicate monitoring event detected within 5 minutes."
        )

    # CREATE MONITORING EVENT
    new_event = MonitoringEvent(
        source=normalized["source"],
        node=normalized["node"],
        event_type=normalized["event_type"],
        severity=normalized["severity"],
        message=normalized["message"],
        fingerprint=fingerprint
    )

    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return {
        "message": "Monitoring event received successfully.",
        "event_id": new_event.id,
        "source": new_event.source,
        "node": new_event.node,
        "severity": new_event.severity,
        "status": new_event.status
    }


@router.get("/")
def list_events(
    db: Session = Depends(get_db),
    current_role: str = Depends(
        require_roles("ADMIN", "MONITORING")
    )
):
    return db.query(MonitoringEvent).order_by(
        MonitoringEvent.id.desc()
    ).all()
