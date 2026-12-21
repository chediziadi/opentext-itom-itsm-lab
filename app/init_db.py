
from app.database import Base, engine, SessionLocal
from app.models import (
    MonitoringEvent,
    Incident,
    IncidentEvent,
    IncidentAudit,
    IncidentPriorityAudit
)


def initialize_database():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        incidents = db.query(Incident).all()

        for incident in incidents:
            existing_link = db.query(IncidentEvent).filter(
                IncidentEvent.incident_id == incident.id,
                IncidentEvent.event_id == incident.source_event_id
            ).first()

            if not existing_link:
                db.add(
                    IncidentEvent(
                        incident_id=incident.id,
                        event_id=incident.source_event_id
                    )
                )

        db.commit()

        print("Database initialized successfully.")
        print("Historical incident events migrated.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    initialize_database()
