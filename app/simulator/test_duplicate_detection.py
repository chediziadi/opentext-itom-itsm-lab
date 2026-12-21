import uuid
import pytest

from fastapi import HTTPException

from app.models import MonitoringEvent
from app.api.events import receive_event
from app.schemas import MonitoringEventCreate


def test_duplicate_monitoring_event_is_rejected(db):
    unique_id = uuid.uuid4().hex[:8].upper()

    event_data = MonitoringEventCreate(
        source="OPSBRIDGE",
        node=f"DUPLICATE-TEST-{unique_id}",
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Duplicate detection test.",
    )

    # First submission must succeed.
    first_result = receive_event(
        event=event_data,
        db=db,
        current_role="ADMIN",
    )

    assert first_result["message"] == (
        "Monitoring event received successfully."
    )

    # Second identical submission must return HTTP 409.
    with pytest.raises(HTTPException) as exc_info:
        receive_event(
            event=event_data,
            db=db,
            current_role="ADMIN",
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == (
        "Duplicate monitoring event detected within 5 minutes."
    )

    # Confirm that only one event was stored.
    matching_events = (
        db.query(MonitoringEvent)
        .filter(MonitoringEvent.id == first_result["event_id"])
        .all()
    )

    assert len(matching_events) == 1