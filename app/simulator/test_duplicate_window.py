import uuid
from datetime import datetime, timedelta, timezone

from app.models import MonitoringEvent
from app.api.events import receive_event
from app.schemas import MonitoringEventCreate


def test_identical_event_is_accepted_after_duplicate_window(db):
    unique_id = uuid.uuid4().hex[:8].upper()

    event_data = MonitoringEventCreate(
        source="OPSBRIDGE",
        node=f"WINDOW-TEST-{unique_id}",
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Testing duplicate detection window.",
    )

    first_result = receive_event(
        event=event_data,
        db=db,
        current_role="ADMIN",
    )

    first_event = db.get(
        MonitoringEvent,
        first_result["event_id"],
    )

    assert first_event is not None

    # Simulate the first event being older than five minutes.
    first_event.created_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(minutes=6)
    )
    db.commit()

    # The identical event should now be accepted.
    second_result = receive_event(
        event=event_data,
        db=db,
        current_role="ADMIN",
    )

    assert second_result["event_id"] != first_result["event_id"]