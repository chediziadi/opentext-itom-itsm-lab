import hashlib
from datetime import datetime
from unittest.mock import patch

import pytest

from app.models import MonitoringEvent, Incident, IncidentEvent
from app.integration.processor import process_event


def test_transaction_rollback_leaves_no_partial_incident(db):
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    node = f"ROLLBACK-TEST-{timestamp}"

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Controlled transaction rollback test.",
        status="NEW",
        fingerprint=hashlib.sha256(node.encode()).hexdigest(),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    event_id = event.id

    with patch(
        "app.integration.processor.link_event_to_incident",
        side_effect=RuntimeError("Controlled transaction failure"),
    ):
        with pytest.raises(
            RuntimeError,
            match="Controlled transaction failure",
        ):
            process_event(event_id, db)

    db.expire_all()

    event = db.get(MonitoringEvent, event_id)

    incident_count = (
        db.query(Incident)
        .filter(Incident.source_event_id == event_id)
        .count()
    )

    link_count = (
        db.query(IncidentEvent)
        .filter(IncidentEvent.event_id == event_id)
        .count()
    )

    assert event.status == "FAILED"
    assert event.processing_attempts == 1
    assert event.failed_attempts == 1
    assert event.last_error == "Controlled transaction failure"
    assert incident_count == 0
    assert link_count == 0