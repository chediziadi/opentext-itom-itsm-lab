import hashlib
import uuid
from unittest.mock import patch

from app.models import (
    MonitoringEvent,
    Incident,
    IntegrationAudit,
    IncidentPriorityAudit,
)
from app.integration.processor import process_event


def test_cross_source_correlation_and_priority_escalation_are_audited(db):
    node = f"AUDIT-CORR-{uuid.uuid4().hex[:8].upper()}"

    def create_event(source, event_type, severity, message):
        fingerprint_data = (
            f"{source}|{node}|{event_type}|{severity}|{message}"
        )

        fingerprint = hashlib.sha256(
            fingerprint_data.encode()
        ).hexdigest()

        event = MonitoringEvent(
            source=source,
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
        first_event = create_event(
            source="OPSBRIDGE",
            event_type="SERVER_DOWN",
            severity="MINOR",
            message="OpsBridge detected a server availability issue.",
        )

        process_event(first_event.id, db)

        incident = (
            db.query(Incident)
            .filter(Incident.source_event_id == first_event.id)
            .first()
        )

        assert incident is not None
        assert incident.severity == "MEDIUM"

        incident_id = incident.id

        second_event = create_event(
            source="NNMI",
            event_type="NETWORK_UNREACHABLE",
            severity="CRITICAL",
            message="NNMi detected network unreachability.",
        )

        process_event(second_event.id, db)

    db.refresh(incident)
    db.refresh(second_event)

    incident_count = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .count()
    )

    priority_audit = (
        db.query(IncidentPriorityAudit)
        .filter(IncidentPriorityAudit.incident_id == incident_id)
        .first()
    )

    audit_records = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.resource_id == str(incident_id),
            IntegrationAudit.action.in_([
                "INCIDENT_CORRELATED",
                "INCIDENT_PRIORITY_ESCALATED",
            ]),
        )
        .all()
    )

    actions = [audit.action for audit in audit_records]

    assert incident_count == 1
    assert incident.severity == "CRITICAL"
    assert second_event.status == "PROCESSED"

    assert priority_audit is not None
    assert priority_audit.old_priority == "MEDIUM"
    assert priority_audit.new_priority == "CRITICAL"

    assert "INCIDENT_CORRELATED" in actions
    assert "INCIDENT_PRIORITY_ESCALATED" in actions