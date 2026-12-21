import hashlib
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.processor import process_event


def test_smax_reconciliation_creates_expected_audit_records(db):
    unique_node = f"SMAX-RECON-{uuid.uuid4().hex[:8].upper()}"
    message = "Audit test: simulated duplicate SMAX incident."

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

    simulated_duplicate = {
        "success": False,
        "duplicate": True,
        "message": "Duplicate external event ID.",
        "external_event_id": str(event.id),
    }

    with patch(
        "app.integration.smax_sync.create_smax_incident",
        return_value=simulated_duplicate,
    ):
        result = process_event(event.id, db)

    print("Processing result:", result)

    incident = (
        db.query(Incident)
        .filter(Incident.source_event_id == event.id)
        .first()
    )

    assert incident is not None, "Local incident was not created."
    assert incident.status == "OPEN"
    assert incident.smax_sync_status == "RECONCILIATION_REQUIRED"
    assert incident.smax_sync_attempts == 1

    audits = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.resource_type == "INCIDENT",
            IntegrationAudit.resource_id == str(incident.id),
            IntegrationAudit.action.in_([
                "SMAX_SYNC_STARTED",
                "SMAX_SYNC_RECONCILIATION_REQUIRED",
            ]),
        )
        .order_by(IntegrationAudit.id)
        .all()
    )

    actions = [audit.action for audit in audits]

    print("Incident number:", incident.incident_number)
    print("Local incident status:", incident.status)
    print("SMAX sync status:", incident.smax_sync_status)
    print("SMAX sync attempts:", incident.smax_sync_attempts)
    print("Last sync error:", incident.smax_last_error)
    print("Audit actions:", actions)

    assert "SMAX_SYNC_STARTED" in actions
    assert "SMAX_SYNC_RECONCILIATION_REQUIRED" in actions

    reconciliation_audit = next(
        audit for audit in audits
        if audit.action == "SMAX_SYNC_RECONCILIATION_REQUIRED"
    )

    assert reconciliation_audit.outcome == "FAILURE"

    for audit in audits:
        print(
            audit.action,
            "| Actor:", audit.actor,
            "| Outcome:", audit.outcome,
            "| Details:", audit.details,
        )