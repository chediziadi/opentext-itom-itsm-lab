
import hashlib
import uuid

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.processor import process_event


def test_informational_event_is_ignored_and_audited(db):
    node = f"AUDIT-INFO-{uuid.uuid4().hex[:8].upper()}"
    message = "Informational monitoring event audit test."

    fingerprint = hashlib.sha256(
        f"OPSBRIDGE|{node}|SERVER_DOWN|INFO|{message}".encode()
    ).hexdigest()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="INFO",
        message=message,
        status="NEW",
        fingerprint=fingerprint,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    event_id = event.id

    result = process_event(event_id, db)

    db.refresh(event)

    incident = (
        db.query(Incident)
        .filter(Incident.source_event_id == event_id)
        .first()
    )

    audit = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.action == "EVENT_IGNORED",
            IntegrationAudit.resource_id == str(event_id),
        )
        .first()
    )

    assert event.status == "PROCESSED"
    assert incident is None
    assert audit is not None
    assert audit.outcome == "SUCCESS"
