import hashlib
import uuid
from unittest.mock import patch

from app.models import MonitoringEvent, Incident
from app.integration.processor import process_event


def test_local_incident_is_created_when_smax_is_unavailable(db):
    node = f"SMAX-OUTAGE-TEST-{uuid.uuid4().hex[:8].upper()}"

    message = "Testing local incident creation during SMAX outage."

    fingerprint = hashlib.sha256(
        f"OPSBRIDGE|{node}|SERVER_DOWN|CRITICAL|{message}".encode()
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

    with patch(
        "app.integration.smax_sync.create_smax_incident",
        return_value={
            "success": False,
            "duplicate": False,
            "error": "Connection refused",
        },
    ) as mock_smax:

        process_event(event.id, db)

    db.refresh(event)

    incident = (
        db.query(Incident)
        .filter(Incident.source_event_id == event.id)
        .first()
    )

    assert event.status == "PROCESSED"
    assert incident is not None
    assert incident.status == "OPEN"
    assert incident.severity == "CRITICAL"

    assert incident.smax_sync_status == "PENDING"
    assert incident.smax_sync_attempts == 1
    assert incident.smax_last_error == "Connection refused"

    mock_smax.assert_called_once()