
from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import MonitoringEvent
from app.security import require_roles

from app.integration.event_service import (
    process_monitoring_event,
    recover_stale_monitoring_events
)

from app.integration.smax_sync import retry_pending_smax_sync


router = APIRouter(
    prefix="/integration",
    tags=["ITOM-ITSM Integration"]
)


@router.post("/process/{event_id}")
def process_monitoring_event_route(
    event_id: int,
    db: Session = Depends(get_db),
    current_role: str = Depends(require_roles("ADMIN"))
):
    result = process_monitoring_event(event_id, db)

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


@router.post("/recover-stale-events")
def recover_stale_monitoring_events_route(
    db: Session = Depends(get_db),
    current_role: str = Depends(require_roles("ADMIN"))
):
    return recover_stale_monitoring_events(db)


@router.post("/retry-pending-smax-sync")
def retry_pending_smax_sync_route(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_role: str = Depends(require_roles("ADMIN"))
):
    return retry_pending_smax_sync(
        db=db,
        limit=limit
    )


@router.get("/processing-metrics")
def get_processing_metrics(
    source: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_role: str = Depends(
        require_roles("ADMIN", "MONITORING")
    )
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date."
        )

    query = db.query(MonitoringEvent)

    if source:
        query = query.filter(
            MonitoringEvent.source == source.strip().upper()
        )

    if start_date:
        query = query.filter(
            MonitoringEvent.created_at >= start_date
        )

    if end_date:
        query = query.filter(
            MonitoringEvent.created_at <= end_date
        )

    total_events = query.count()

    processed_count = query.filter(
        MonitoringEvent.status == "PROCESSED"
    ).count()

    failed_count = query.filter(
        MonitoringEvent.status == "FAILED"
    ).count()

    processing_count = query.filter(
        MonitoringEvent.status == "PROCESSING"
    ).count()

    new_count = query.filter(
        MonitoringEvent.status == "NEW"
    ).count()

    total_failed_attempts = query.with_entities(
        func.coalesce(
            func.sum(MonitoringEvent.failed_attempts), 0
        )
    ).scalar()

    total_attempts = query.with_entities(
        func.coalesce(
            func.sum(MonitoringEvent.processing_attempts), 0
        )
    ).scalar()

    events_retried = query.filter(
        MonitoringEvent.processing_attempts > 1
    ).count()

    total_retries = sum(
        max(event.processing_attempts - 1, 0)
        for event in query.all()
    )

    completed_attempts = processed_count + failed_count

    success_rate = (
        (processed_count / completed_attempts) * 100
        if completed_attempts > 0 else 0
    )

    processed_events = query.filter(
        MonitoringEvent.status == "PROCESSED",
        MonitoringEvent.processing_started_at.isnot(None),
        MonitoringEvent.processing_completed_at.isnot(None)
    ).order_by(
        MonitoringEvent.id.desc()
    ).all()

    duration_records = []

    for event in processed_events:
        duration = (
            event.processing_completed_at -
            event.processing_started_at
        ).total_seconds() * 1000

        if duration >= 0:
            duration_records.append((event, duration))

    durations = [
        duration for event, duration in duration_records
    ]

    average_duration = (
        sum(durations) / len(durations) if durations else 0
    )

    minimum_duration = min(durations) if durations else 0
    maximum_duration = max(durations) if durations else 0

    displayed_records = duration_records[:limit]

    return {
        "filters": {
            "source": source.strip().upper() if source else None,
            "start_date": start_date,
            "end_date": end_date,
            "limit": limit
        },
        "total_events": total_events,
        "event_status": {
            "processed": processed_count,
            "failed": failed_count,
            "processing": processing_count,
            "new": new_count
        },
        "success_rate_percent": round(success_rate, 2),
        "reliability": {
            "total_processing_attempts": total_attempts,
            "total_failed_attempts": total_failed_attempts,
            "total_retries": total_retries,
            "events_retried": events_retried
        },
        "processing_duration": {
            "measured_events": len(durations),
            "average_duration_ms": round(average_duration, 3),
            "minimum_duration_ms": round(minimum_duration, 3),
            "maximum_duration_ms": round(maximum_duration, 3)
        },
        "events": [
            {
                "event_id": event.id,
                "source": event.source,
                "node": event.node,
                "event_type": event.event_type,
                "severity": event.severity,
                "status": event.status,
                "processing_attempts": event.processing_attempts,
                "failed_attempts": event.failed_attempts,
                "last_error": event.last_error,
                "duration_ms": round(duration, 3)
            }
            for event, duration in displayed_records
        ]
    }
