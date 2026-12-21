
from sqlalchemy.orm import Session

from app.integration.processor import (
    process_event,
    recover_stale_events
)


def process_monitoring_event(
    event_id: int,
    db: Session
):
    """
    Service-layer entry point for monitoring event processing.
    """

    return process_event(event_id, db)


def recover_stale_monitoring_events(
    db: Session
):
    """
    Service-layer entry point for stale event recovery.
    """

    return recover_stale_events(db)
