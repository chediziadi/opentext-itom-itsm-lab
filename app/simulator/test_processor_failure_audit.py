import hashlib
import uuid

from app.models import MonitoringEvent, IntegrationAudit
from app.integration.processor import process_event


def test_processor_records_failure_audit(db):
    node = f"AUDIT-FAIL-{uuid.uuid4().hex[:8].upper()}"

    message = "Testing processor failure audit."

    fingerprint = hashlib.sha256(
        f"OPSBRIDGE|{node}|SERVER_DOWN|INVALID|{message}".encode()
    ).hexdigest()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="INVALID",
        message=message,
        status="NEW",
        fingerprint=fingerprint,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    event_id = event.id

    process_event(event_id, db)

    db.refresh(event)

    failure_audits = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.action == "EVENT_PROCESSING_FAILED",
            IntegrationAudit.resource_id == str(event_id),
        )
        .all()
    )

    assert event.status == "FAILED"
    assert event.failed_attempts == 1
    assert event.last_error == "Unsupported event severity."
    assert len(failure_audits) == 1
    assert failure_audits[0].outcome == "FAILURE"