import json
import uuid

from app.models import MonitoringEvent, Incident, IntegrationAudit
from app.integration.audit_service import record_audit


def test_complete_incident_audit_history(db):
    unique_id = uuid.uuid4().hex[:10].upper()
    node = f"AUDIT-HISTORY-{unique_id}"

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Complete incident audit history test.",
        status="PROCESSED",
        fingerprint=uuid.uuid4().hex,
    )

    db.add(event)
    db.flush()

    incident = Incident(
        incident_number=f"AUDIT-HISTORY-{unique_id}",
        title="Complete audit history test",
        description="Testing complete incident audit history.",
        severity="CRITICAL",
        status="OPEN",
        source_event_id=event.id,
        smax_sync_status="SYNCED",
        smax_sync_attempts=1,
        smax_incident_id=f"SMAX-TEST-{unique_id}",
    )

    db.add(incident)
    db.flush()

    required_actions = [
        "INCIDENT_CREATED",
        "SMAX_SYNC_STARTED",
        "SMAX_SYNC_SUCCEEDED",
    ]

    for action in required_actions:
        record_audit(
            db=db,
            action=action,
            resource_type="INCIDENT",
            resource_id=str(incident.id),
            actor="INTEGRATION_ENGINE",
            outcome="SUCCESS",
            details={"test": True, "action": action},
        )

    db.commit()
    db.refresh(incident)

    audits = (
        db.query(IntegrationAudit)
        .filter(
            IntegrationAudit.resource_type == "INCIDENT",
            IntegrationAudit.resource_id == str(incident.id),
        )
        .order_by(IntegrationAudit.id)
        .all()
    )

    print("Incident:", incident.incident_number)
    print("Incident status:", incident.status)
    print("SMAX status:", incident.smax_sync_status)
    print("\nComplete audit history:")

    for audit in audits:
        details = json.loads(audit.details) if audit.details else {}
        print(
            f"{audit.id} | {audit.action} | "
            f"{audit.actor} | {audit.outcome} | {details}"
        )

    actions = [audit.action for audit in audits]

    assert actions == required_actions
    assert incident.smax_sync_status == "SYNCED"
    assert incident.smax_incident_id is not None