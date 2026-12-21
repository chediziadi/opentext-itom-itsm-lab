import hashlib
import uuid
from datetime import datetime, timezone

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.processor import process_event


def test_smax_sync_creates_expected_audit_records(db):
    unique_node = f"SMAX-AUDIT-{uuid.uuid4().hex[:8].upper()}"
    message = "Audit test: simulated critical server outage."

    fingerprint_data = (
        f"OPSBRIDGE|{unique_node}|SERVER_DOWN|CRITICAL|{message}"
    )

    fingerprint = hashlib.sha256(
        fingerprint_data.encode("utf-8")
    ).hexdigest()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=unique_node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=message,
        fingerprint=fingerprint,
        status="NEW",
        created_at=datetime.now(timezone.utc),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    result = process_event(event.id, db)
    print("Processing result:", result)

    incident = (
        db.query(Incident)
        .filter(Incident.source_event_id == event.id)
        .first()
    )

    assert incident is not None, "Local incident was not created."
    assert incident.smax_sync_status == "SYNCED", (
        f"Expected SYNCED, got {incident.smax_sync_status}"
    )
    assert incident.smax_incident_id is not None, (
        "SMAX incident ID is missing."
    )

    audits = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.resource_type == "INCIDENT",
            IntegrationAudit.resource_id == str(incident.id),
            IntegrationAudit.action.in_([
                "SMAX_SYNC_STARTED",
                "SMAX_SYNC_SUCCEEDED",
            ]),
        )
        .order_by(IntegrationAudit.id)
        .all()
    )

    actions = [audit.action for audit in audits]

    print("Incident number:", incident.incident_number)
    print("SMAX sync status:", incident.smax_sync_status)
    print("SMAX incident ID:", incident.smax_incident_id)
    print("Audit actions:", actions)

    assert "SMAX_SYNC_STARTED" in actions
    assert "SMAX_SYNC_SUCCEEDED" in actions

    for audit in audits:
        print(
            audit.action,
            "| Actor:", audit.actor,
            "| Outcome:", audit.outcome,
            "| Details:", audit.details,
        )