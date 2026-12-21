from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from sqlalchemy import update

from app.models import (
    MonitoringEvent,
    Incident,
    IncidentEvent,
    IncidentPriorityAudit,
    IncidentAudit
)

from app.config import settings
from app.logging_config import get_logger
from app.integration.smax_sync import sync_incident_to_smax
from app.integration.audit_service import record_audit


def utc_now_naive():
    """
    Return the current UTC time as a naive datetime.

    Keeps compatibility with the existing SQLite timestamp convention.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


MAX_PROCESSING_ATTEMPTS = settings.MAX_PROCESSING_ATTEMPTS
logger = get_logger(__name__)


SEVERITY_PRIORITY = {
    "INFO": "LOW",
    "WARNING": "LOW",
    "MINOR": "MEDIUM",
    "MAJOR": "HIGH",
    "CRITICAL": "CRITICAL"
}

PRIORITY_RANK = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4
}

CORRELATION_WINDOW_MINUTES = settings.CORRELATION_WINDOW_MINUTES

EVENT_CORRELATION_GROUPS = {
    "AVAILABILITY": {
        "SERVER_DOWN",
        "NETWORK_UNREACHABLE"
    },
    "PERFORMANCE": {
        "HIGH_CPU",
        "LOW_CPU"
    }
}


def get_event_correlation_group(event_type: str):
    for group_name, event_types in EVENT_CORRELATION_GROUPS.items():
        if event_type in event_types:
            return group_name

    return None


def link_event_to_incident(
    event_id: int,
    incident_id: int,
    db: Session
):
    existing_link = db.query(IncidentEvent).filter(
        IncidentEvent.event_id == event_id,
        IncidentEvent.incident_id == incident_id
    ).first()

    if not existing_link:
        db.add(
            IncidentEvent(
                event_id=event_id,
                incident_id=incident_id
            )
        )


def recover_stale_events(db: Session):
    stale_cutoff = utc_now_naive() - timedelta(
        minutes=settings.STALE_EVENT_TIMEOUT_MINUTES
    )

    try:
        result = db.execute(
            update(MonitoringEvent)
            .where(
                MonitoringEvent.status == "PROCESSING",
                MonitoringEvent.processing_started_at.isnot(None),
                MonitoringEvent.processing_started_at < stale_cutoff
            )
            .values(
                status="NEW",
                processing_started_at=None
            )
        )

        recovered_count = max(0, result.rowcount or 0)

        if recovered_count:
            record_audit(
                db=db,
                action="STALE_EVENTS_RECOVERED",
                resource_type="SYSTEM",
                resource_id=None,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"recovered_count": recovered_count}
            )

        db.commit()

        logger.info(
            "Stale event recovery completed. recovered_count=%s",
            recovered_count
        )

        return {
            "message": "Stale event recovery completed.",
            "recovered_count": recovered_count
        }

    except Exception:
        db.rollback()
        raise


def process_event(event_id: int, db: Session):
    claimed = False

    logger.info(
        "Event processing requested. event_id=%s",
        event_id
    )

    try:
        # FIND EVENT

        event = db.query(MonitoringEvent).filter(
            MonitoringEvent.id == event_id
        ).first()

        if not event:
            return {"error": "Monitoring event not found."}

        # MAXIMUM PROCESSING ATTEMPTS

        if event.processing_attempts >= MAX_PROCESSING_ATTEMPTS:
            logger.warning(
                "Event processing blocked: maximum attempts reached. "
                "event_id=%s attempts=%s",
                event.id,
                event.processing_attempts
            )

            return {
                "error": (
                    f"Maximum processing attempts "
                    f"({MAX_PROCESSING_ATTEMPTS}) reached."
                )
            }

        # ATOMIC EVENT CLAIM

        claim_result = db.execute(
            update(MonitoringEvent)
            .where(
                MonitoringEvent.id == event_id,
                MonitoringEvent.status.in_(["NEW", "FAILED"]),
                MonitoringEvent.processing_attempts
                < MAX_PROCESSING_ATTEMPTS
            )
            .values(
                status="PROCESSING",
                processing_started_at=utc_now_naive(),
                processing_completed_at=None,
                processing_attempts=MonitoringEvent.processing_attempts + 1,
                last_error=None
            )
        )

        if claim_result.rowcount != 1:
            db.rollback()

            return {
                "error": (
                    "Event is already being processed, "
                    "has already been processed, "
                    "or has reached its maximum processing attempts."
                )
            }

        record_audit(
            db=db,
            action="EVENT_CLAIMED",
            resource_type="EVENT",
            resource_id=event_id,
            actor="INTEGRATION_ENGINE",
            outcome="SUCCESS",
            details={}
        )

        db.commit()
        claimed = True

        db.refresh(event)

        # RECOVERY EVENT PROCESSING

        if event.event_type == "SERVER_RECOVERED":

            incident = (
                db.query(Incident)
                .join(
                    MonitoringEvent,
                    Incident.source_event_id == MonitoringEvent.id
                )
                .filter(
                    MonitoringEvent.node == event.node,
                    MonitoringEvent.event_type.in_(
                        EVENT_CORRELATION_GROUPS["AVAILABILITY"]
                    ),
                    Incident.status.in_(["OPEN", "IN_PROGRESS"])
                )
                .order_by(Incident.id.desc())
                .first()
            )

            if not incident:
                event.status = "PROCESSED"
                event.processing_completed_at = utc_now_naive()

                record_audit(
                    db=db,
                    action="EVENT_PROCESSED",
                    resource_type="EVENT",
                    resource_id=event.id,
                    actor="INTEGRATION_ENGINE",
                    outcome="SUCCESS",
                    details={"reason": "NO_ACTIVE_INCIDENT"}
                )

                db.commit()

                return {
                    "message": (
                        "Recovery received, but no active incident was found."
                    ),
                    "event_id": event.id
                }

            link_event_to_incident(event.id, incident.id, db)

            old_status = incident.status
            incident.status = "RESOLVED"

            event.status = "PROCESSED"
            event.processing_completed_at = utc_now_naive()

            audit = IncidentAudit(
                incident_id=incident.id,
                old_status=old_status,
                new_status="RESOLVED",
                changed_by="INTEGRATION_ENGINE"
            )

            db.add(audit)

            record_audit(
                db=db,
                action="INCIDENT_RESOLVED",
                resource_type="INCIDENT",
                resource_id=incident.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={
                    "event_id": event.id,
                    "old_status": old_status,
                    "new_status": "RESOLVED"
                }
            )

            record_audit(
                db=db,
                action="EVENT_PROCESSED",
                resource_type="EVENT",
                resource_id=event.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"incident_id": incident.id}
            )

            db.commit()

            return {
                "message": (
                    "Recovery detected. Incident automatically resolved."
                ),
                "incident_number": incident.incident_number,
                "new_status": incident.status
            }

        # SEVERITY MAPPING

        priority = SEVERITY_PRIORITY.get(event.severity)

        if priority is None:
            event.status = "FAILED"
            event.failed_attempts += 1
            event.last_error = "Unsupported event severity."
            event.processing_completed_at = utc_now_naive()

            record_audit(
                db=db,
                action="EVENT_PROCESSING_FAILED",
                resource_type="EVENT",
                resource_id=event.id,
                actor="INTEGRATION_ENGINE",
                outcome="FAILURE",
                details={"reason": "UNSUPPORTED_SEVERITY"}
            )

            db.commit()

            return {"error": "Unsupported event severity."}

        # IGNORE INFORMATIONAL AND WARNING EVENTS

        if event.severity in ["INFO", "WARNING"]:
            logger.info(
                "Event ignored: non-actionable severity. "
                "event_id=%s severity=%s node=%s",
                event.id,
                event.severity,
                event.node
            )

            event.status = "PROCESSED"
            event.processing_completed_at = utc_now_naive()

            record_audit(
                db=db,
                action="EVENT_IGNORED",
                resource_type="EVENT",
                resource_id=event.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"severity": event.severity}
            )

            record_audit(
                db=db,
                action="EVENT_PROCESSED",
                resource_type="EVENT",
                resource_id=event.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"reason": "NON_ACTIONABLE_SEVERITY"}
            )

            db.commit()

            return {
                "message": "Event processed without incident creation.",
                "event_id": event.id
            }

        # CROSS-SOURCE EVENT CORRELATION

        event_group = get_event_correlation_group(event.event_type)

        existing_incident = None

        if event_group:

            correlation_cutoff = utc_now_naive() - timedelta(
                minutes=CORRELATION_WINDOW_MINUTES
            )

            candidate_incidents = (
                db.query(Incident)
                .join(
                    MonitoringEvent,
                    Incident.source_event_id == MonitoringEvent.id
                )
                .filter(
                    MonitoringEvent.node == event.node,
                    MonitoringEvent.created_at >= correlation_cutoff,
                    Incident.status.in_(["OPEN", "IN_PROGRESS"])
                )
                .order_by(Incident.id.desc())
                .all()
            )

            for candidate in candidate_incidents:

                candidate_event_type = db.query(
                    MonitoringEvent.event_type
                ).filter(
                    MonitoringEvent.id == candidate.source_event_id
                ).scalar()

                candidate_group = get_event_correlation_group(
                    candidate_event_type
                )

                if candidate_group == event_group:
                    existing_incident = candidate
                    break

        # CORRELATE WITH EXISTING INCIDENT

        if existing_incident:

            logger.info(
                "Event correlated with existing incident. "
                "event_id=%s incident_number=%s",
                event.id,
                existing_incident.incident_number
            )

            link_event_to_incident(
                event.id,
                existing_incident.id,
                db
            )

            old_priority = existing_incident.severity
            priority_changed = False

            if PRIORITY_RANK[priority] > PRIORITY_RANK[old_priority]:

                existing_incident.severity = priority

                audit = IncidentPriorityAudit(
                    incident_id=existing_incident.id,
                    old_priority=old_priority,
                    new_priority=priority,
                    changed_by="INTEGRATION_ENGINE"
                )

                db.add(audit)
                priority_changed = True

                record_audit(
                    db=db,
                    action="INCIDENT_PRIORITY_ESCALATED",
                    resource_type="INCIDENT",
                    resource_id=existing_incident.id,
                    actor="INTEGRATION_ENGINE",
                    outcome="SUCCESS",
                    details={
                        "event_id": event.id,
                        "old_priority": old_priority,
                        "new_priority": priority
                    }
                )

            event.status = "PROCESSED"
            event.processing_completed_at = utc_now_naive()

            record_audit(
                db=db,
                action="INCIDENT_CORRELATED",
                resource_type="INCIDENT",
                resource_id=existing_incident.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"event_id": event.id}
            )

            record_audit(
                db=db,
                action="EVENT_PROCESSED",
                resource_type="EVENT",
                resource_id=event.id,
                actor="INTEGRATION_ENGINE",
                outcome="SUCCESS",
                details={"incident_id": existing_incident.id}
            )

            db.commit()

            logger.info(
                "Event processing completed successfully. "
                "event_id=%s attempts=%s",
                event.id,
                event.processing_attempts
            )

            return {
                "message": "Event correlated with an existing incident.",
                "incident_number": existing_incident.incident_number,
                "severity": existing_incident.severity,
                "priority_changed": priority_changed
            }

        # CREATE A NEW LOCAL INCIDENT

        incident = Incident(
            incident_number=f"INC-{event.id:06d}",
            title=f"{event.event_type} - {event.node}",
            description=event.message,
            severity=priority,
            status="OPEN",
            source_event_id=event.id
        )

        db.add(incident)

        event.status = "PROCESSED"
        event.processing_completed_at = utc_now_naive()

        db.flush()

        link_event_to_incident(
            event.id,
            incident.id,
            db
        )

        record_audit(
            db=db,
            action="INCIDENT_CREATED",
            resource_type="INCIDENT",
            resource_id=incident.id,
            actor="INTEGRATION_ENGINE",
            outcome="SUCCESS",
            details={
                "event_id": event.id,
                "incident_number": incident.incident_number
            }
        )

        record_audit(
            db=db,
            action="EVENT_PROCESSED",
            resource_type="EVENT",
            resource_id=event.id,
            actor="INTEGRATION_ENGINE",
            outcome="SUCCESS",
            details={"incident_id": incident.id}
        )

        db.commit()
        db.refresh(incident)

        logger.info(
            "Incident created successfully. "
            "event_id=%s incident_number=%s severity=%s",
            event.id,
            incident.incident_number,
            incident.severity
        )

        # SEND NEW INCIDENT TO SMAX

        try:
            smax_result = sync_incident_to_smax(
                incident_id=incident.id,
                db=db
            )

        except Exception as exc:
            db.rollback()

            logger.exception(
                "Unexpected SMAX synchronization failure. event_id=%s",
                event_id
            )

            smax_result = {
                "success": False,
                "error": str(exc),
                "message": (
                    "Local incident created successfully, "
                    "but SMAX synchronization failed."
                )
            }

        if smax_result.get("success"):
            logger.info(
                "SMAX incident created successfully. event_id=%s",
                event.id
            )
        else:
            logger.error(
                "SMAX incident synchronization failed. "
                "event_id=%s result=%s",
                event.id,
                smax_result
            )

        return {
            "message": "Incident created successfully.",
            "incident_number": incident.incident_number,
            "title": incident.title,
            "severity": incident.severity,
            "status": incident.status,
            "source_event_id": event.id,
            "smax": smax_result
        }

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Event processing failed. event_id=%s error=%s",
            event_id,
            str(exc)
        )

        # RECORD PROCESSING FAILURE

        if claimed:
            try:
                failure_result = db.execute(
                    update(MonitoringEvent)
                    .where(
                        MonitoringEvent.id == event_id,
                        MonitoringEvent.status == "PROCESSING"
                    )
                    .values(
                        status="FAILED",
                        failed_attempts=MonitoringEvent.failed_attempts + 1,
                        last_error=str(exc)[:5000],
                        processing_completed_at=utc_now_naive()
                    )
                )

                if failure_result.rowcount == 1:
                    record_audit(
                        db=db,
                        action="EVENT_PROCESSING_FAILED",
                        resource_type="EVENT",
                        resource_id=event_id,
                        actor="INTEGRATION_ENGINE",
                        outcome="FAILURE",
                        details={"error_type": type(exc).__name__}
                    )

                db.commit()

            except Exception:
                db.rollback()

        raise