from datetime import datetime, timedelta, timezone
import hashlib
import json
import uuid

from app.models import MonitoringEvent, IntegrationAudit
from app.integration.processor import recover_stale_events


def test_stale_event_recovery_creates_aggregate_audit(db):
    node = f"AUDIT-STALE-{uuid.uuid4().hex[:8].upper()}"

    message = "Testing stale event recovery audit."

    fingerprint = hashlib.sha256(
        f"OPSBRIDGE|{node}|SERVER_DOWN|CRITICAL|{message}".encode()
    ).hexdigest()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=message,
        status="PROCESSING",
        fingerprint=fingerprint,
        processing_started_at=(
            datetime.now(timezone.utc) - timedelta(hours=1)
        ),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    result = recover_stale_events(db)

    db.refresh(event)

    audit = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.action == "STALE_EVENTS_RECOVERED",
            IntegrationAudit.resource_type == "SYSTEM",
            IntegrationAudit.resource_id.is_(None),
        )
        .order_by(IntegrationAudit.id.desc())
        .first()
    )

    assert event.status == "NEW"
    assert result["recovered_count"] >= 1

    assert audit is not None
    assert audit.outcome == "SUCCESS"

    audit_details = json.loads(audit.details)

    assert audit_details["recovered_count"] == result["recovered_count"]