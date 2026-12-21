import uuid
from unittest.mock import patch

from app.models import MonitoringEvent, Incident
from app.config import settings
from app.integration.smax_sync import retry_pending_smax_sync


def test_retry_skips_incidents_at_maximum_attempts(db):
    unique_id = uuid.uuid4().hex[:10].upper()

    event = MonitoringEvent(
        source="OPSBRIDGE",
        node=f"RETRY-LIMIT-{unique_id}",
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Testing maximum retry limit.",
        status="PROCESSED",
        fingerprint=f"RETRY-LIMIT-{unique_id}",
    )

    db.add(event)
    db.flush()

    incident = Incident(
        incident_number=f"RETRY-LIMIT-{unique_id}",
        source_event_id=event.id,
        title="SERVER_DOWN - RETRY LIMIT TEST",
        description="Testing maximum retry limit.",
        severity="CRITICAL",
        status="OPEN",
        smax_sync_status="PENDING",
        smax_sync_attempts=settings.MAX_SMAX_SYNC_ATTEMPTS,
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    incident_id = incident.id

    original_query = db.query

    def isolated_query(*entities):
        query = original_query(*entities)

        if entities == (Incident,):
            query = query.filter(Incident.id == incident_id)

        return query

    with patch.object(db, "query", side_effect=isolated_query):
        with patch(
            "app.integration.smax_sync.create_smax_incident"
        ) as mock_smax:

            result = retry_pending_smax_sync(db, limit=1)

    db.refresh(incident)

    assert result["total_attempted"] == 0
    assert incident.smax_sync_attempts == settings.MAX_SMAX_SYNC_ATTEMPTS
    assert incident.smax_sync_status == "PENDING"

    mock_smax.assert_not_called()