import hashlib
import uuid
from unittest.mock import patch

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.processor import process_event


def test_processor_creates_expected_audit_records(db):
    node = f"AUDIT-TEST-{uuid.uuid4().hex[:8].upper()}"

    message = "Testing automatic processor audit logging."

    fingerprint_data = (
        f"OPSBRIDGE|{node}|SERVER_DOWN|CRITICAL|{message}"
    )

    fingerprint = hashlib.sha256(
        fingerprint_data.encode()
    ).hexdigest()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=message,
        status="NEW",
        fingerprint=fingerprint,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    event_id = event.id

    with patch(
        "app.integration.processor.sync_incident_to_smax",
        return_value={"success": True, "test": True},
    ):
        process_event(event_id, db)

    db.refresh(event)

    incident = (
        db.query(Incident)
        .filter(Incident.source_event_id == event_id)
        .first()
    )

    assert event.status == "PROCESSED"
    assert incident is not None

    audit_records = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.resource_id.in_([
                str(event_id),
                str(incident.id),
            ])
        )
        .order_by(IntegrationAudit.id.asc())
        .all()
    )

    actions = [audit.action for audit in audit_records]

    assert "EVENT_CLAIMED" in actions
    assert "EVENT_PROCESSED" in actions
    assert "INCIDENT_CREATED" in actions