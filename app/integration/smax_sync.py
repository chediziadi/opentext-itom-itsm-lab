
from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Incident, MonitoringEvent
from app.integration.smax_client import create_smax_incident
from app.integration.audit_service import record_audit
from app.logging_config import get_logger
from app.config import settings


logger = get_logger(__name__)

MAX_SMAX_SYNC_ATTEMPTS = settings.MAX_SMAX_SYNC_ATTEMPTS


def sync_incident_to_smax(
    incident_id: int,
    db: Session
):
    claimed = False

    try:
        incident = db.query(Incident).filter(
            Incident.id == incident_id
        ).first()

        if not incident:
            return {
                "success": False,
                "error": "Local incident not found."
            }

        if incident.smax_sync_status == "SYNCED":
            return {
                "success": True,
                "message": "Incident already synchronized.",
                "smax_incident_id": incident.smax_incident_id
            }

        if incident.smax_sync_attempts >= MAX_SMAX_SYNC_ATTEMPTS:
            return {
                "success": False,
                "error": "Maximum SMAX synchronization attempts reached."
            }

        event = db.query(MonitoringEvent).filter(
            MonitoringEvent.id == incident.source_event_id
        ).first()

        if not event:
            return {
                "success": False,
                "error": "Source monitoring event not found."
            }

        # ATOMIC SYNCHRONIZATION CLAIM

        claim_result = db.execute(
            update(Incident)
            .where(
                Incident.id == incident_id,
                Incident.smax_sync_status == "PENDING",
                Incident.smax_sync_attempts < MAX_SMAX_SYNC_ATTEMPTS
            )
            .values(
                smax_sync_status="SYNCING",
                smax_sync_attempts=Incident.smax_sync_attempts + 1,
                smax_last_error=None
            )
        )

        if claim_result.rowcount != 1:
            db.rollback()

            return {
                "success": False,
                "error": (
                    "Incident is already synchronizing, "
                    "already synchronized, requires reconciliation, "
                    "or has reached its retry limit."
                )
            }

        # RECORD SYNCHRONIZATION START

        record_audit(
            db=db,
            action="SMAX_SYNC_STARTED",
            resource_type="INCIDENT",
            resource_id=incident.id,
            actor="INTEGRATION_ENGINE",
            outcome="SUCCESS",
            details={
                "incident_number": incident.incident_number,
                "attempt": incident.smax_sync_attempts
            }
        )

        db.commit()
        claimed = True

        db.refresh(incident)

        # SEND INCIDENT TO SMAX

        result = create_smax_incident(
            title=incident.title,
            description=incident.description,
            severity=incident.severity,
            node=event.node,
            source=event.source,
            event_id=event.id
        )

        # SUCCESSFUL SYNCHRONIZATION

        if result.get("success"):
            response_data = result.get("data", {})
            smax_incident = response_data.get("incident", {})

            smax_number = smax_incident.get("smax_number")

            if not smax_number:
                raise ValueError(
                    "SMAX response does not contain an incident number."
                )

            incident.smax_sync_status = "SYNCED"
            incident.smax_incident_id = smax_number
            incident.smax_last_error = None
            incident.smax_last_synced_at = datetime.now(timezone.utc)

            record_audit(
                db=db,
                action="SMAX_SYNC_SUCCEEDED",
                resource_type="INCIDENT",
                resource_id=incident.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={
                    "incident_number": incident.incident_number,
                    "smax_incident_id": smax_number,
                    "attempt": incident.smax_sync_attempts
                }
            )

            db.commit()

            logger.info(
                "Incident synchronized with SMAX. "
                "local_incident=%s smax_incident=%s",
                incident.incident_number,
                smax_number
            )

            return {
                "success": True,
                "smax_incident_id": smax_number
            }

        # FAILED SYNCHRONIZATION

        error_message = (
            result.get("error")
            or result.get("message")
            or "Unknown SMAX synchronization error."
        )

        # Duplicate or uncertain remote outcomes require reconciliation.

        if result.get("duplicate"):
            incident.smax_sync_status = "RECONCILIATION_REQUIRED"

        elif (
            "Connection refused" in error_message
            or "10061" in error_message
        ):
            incident.smax_sync_status = "PENDING"

        else:
            incident.smax_sync_status = "RECONCILIATION_REQUIRED"

        incident.smax_last_error = error_message[:5000]

        if incident.smax_sync_status == "RECONCILIATION_REQUIRED":
            audit_action = "SMAX_SYNC_RECONCILIATION_REQUIRED"
        else:
            audit_action = "SMAX_SYNC_FAILED"

        record_audit(
            db=db,
            action=audit_action,
            resource_type="INCIDENT",
            resource_id=incident.id,
            actor="INTEGRATION_ENGINE",
            outcome="FAILURE",
            details={
                "incident_number": incident.incident_number,
                "sync_status": incident.smax_sync_status,
                "attempt": incident.smax_sync_attempts,
                "error_type": type(error_message).__name__
            }
        )

        db.commit()

        logger.error(
            "SMAX synchronization failed. incident=%s error=%s",
            incident.incident_number,
            error_message
        )

        return {
            "success": False,
            "error": error_message,
            "sync_status": incident.smax_sync_status
        }

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Unexpected SMAX synchronization failure. incident_id=%s",
            incident_id
        )

        if claimed:
            try:
                db.execute(
                    update(Incident)
                    .where(
                        Incident.id == incident_id,
                        Incident.smax_sync_status == "SYNCING"
                    )
                    .values(
                        smax_sync_status="RECONCILIATION_REQUIRED",
                        smax_last_error=str(exc)[:5000]
                    )
                )

                record_audit(
                    db=db,
                    action="SMAX_SYNC_RECONCILIATION_REQUIRED",
                    resource_type="INCIDENT",
                    resource_id=incident_id,
                    actor="INTEGRATION_ENGINE",
                    outcome="FAILURE",
                    details={
                        "error_type": type(exc).__name__,
                        "reason": "Unexpected synchronization exception."
                    }
                )

                db.commit()

            except Exception:
                db.rollback()

                logger.exception(
                    "Failed to persist SMAX synchronization error. "
                    "incident_id=%s",
                    incident_id
                )

        return {
            "success": False,
            "error": str(exc)
        }


def retry_pending_smax_sync(
    db: Session,
    limit: int = 50
):
    pending_incidents = (
        db.query(Incident)
        .filter(
            Incident.smax_sync_status == "PENDING",
            Incident.smax_sync_attempts < MAX_SMAX_SYNC_ATTEMPTS
        )
        .order_by(Incident.id.asc())
        .limit(limit)
        .all()
    )

    results = []

    for incident in pending_incidents:
        result = sync_incident_to_smax(
            incident_id=incident.id,
            db=db
        )

        results.append({
            "incident_number": incident.incident_number,
            "result": result
        })

    return {
        "total_attempted": len(results),
        "results": results
    }
