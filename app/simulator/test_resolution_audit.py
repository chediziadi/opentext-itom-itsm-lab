import hashlib
import uuid
from unittest.mock import patch

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.processor import process_event


def test_server_recovery_resolves_incident_and_creates_audit(db):
    node = f"AUDIT-RECOVERY-{uuid.uuid4().hex[:8].upper()}"

    def create_event(event_type, severity, message):
        fingerprint = hashlib.sha256(
            f"OPSBRIDGE|{node}|{event_type}|{severity}|{message}".encode()
        ).hexdigest()

        event = MonitoringEvent(
            source="OPSBRIDGE",
            node=node,
            event_type=event_type,
            severity=severity,
            message=message,
            status="NEW",
            fingerprint=fingerprint,
        )

        db.add(event)
        db.commit()
        db.refresh(event)
        return event

    with patch(
        "app.integration.processor.sync_incident_to_smax",
        return_value={"success": True, "test": True},
    ):
        outage = create_event(
            "SERVER_DOWN",
            "CRITICAL",
            "Server outage detected.",
        )

        process_event(outage.id, db)

        incident = (
            db.query(Incident)
            .filter(Incident.source_event_id == outage.id)
            .first()
        )

        assert incident is not None
        assert incident.status == "OPEN"

        recovery = create_event(
            "SERVER_RECOVERED",
            "INFO",
            "Server recovery detected.",
        )

        process_event(recovery.id, db)

    db.refresh(incident)
    db.refresh(recovery)

    resolution_audit = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.action == "INCIDENT_RESOLVED",
            IntegrationAudit.resource_id == str(incident.id),
        )
        .first()
    )

    assert incident.status == "RESOLVED"
    assert recovery.status == "PROCESSED"
    assert resolution_audit is not None
    assert resolution_audit.outcome == "SUCCESS"