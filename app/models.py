
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Text,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class MonitoringEvent(Base):
    __tablename__ = "monitoring_events"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False)
    node = Column(String(100), nullable=False)
    event_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)

    status = Column(String(30), default="NEW")
    fingerprint = Column(String(255), nullable=False, index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)

    processing_attempts = Column(Integer, default=0, nullable=False)
    failed_attempts = Column(Integer, default=0, nullable=False)
    last_error = Column(Text, nullable=True)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_number = Column(String(30), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False)
    status = Column(String(30), default="OPEN")

    source_event_id = Column(
        Integer,
        ForeignKey("monitoring_events.id"),
        nullable=False
    )

    # SMAX synchronization tracking

    smax_sync_status = Column(
        String(30),
        default="PENDING",
        nullable=False
    )

    smax_incident_id = Column(String(100), nullable=True)

    smax_last_error = Column(Text, nullable=True)

    smax_sync_attempts = Column(
        Integer,
        default=0,
        nullable=False
    )

    smax_last_synced_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class IncidentEvent(Base):
    __tablename__ = "incident_events"

    __table_args__ = (
        UniqueConstraint(
            "incident_id",
            "event_id",
            name="uq_incident_event"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id"),
        nullable=False
    )

    event_id = Column(
        Integer,
        ForeignKey("monitoring_events.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class IncidentAudit(Base):
    __tablename__ = "incident_audits"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id"),
        nullable=False
    )

    old_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=False)
    changed_by = Column(String(100), default="API")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class IncidentPriorityAudit(Base):
    __tablename__ = "incident_priority_audits"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id"),
        nullable=False
    )

    old_priority = Column(String(20), nullable=False)
    new_priority = Column(String(20), nullable=False)
    changed_by = Column(String(100), default="INTEGRATION_ENGINE")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )



class IntegrationAudit(Base):
    __tablename__ = "integration_audits"

    id = Column(Integer, primary_key=True, index=True)

    action = Column(
        String(100),
        nullable=False,
        index=True
    )

    resource_type = Column(
        String(50),
        nullable=False,
        index=True
    )

    resource_id = Column(
        String(100),
        nullable=True,
        index=True
    )

    actor = Column(
        String(100),
        nullable=False
    )

    outcome = Column(
        String(30),
        nullable=False,
        index=True
    )

    details = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )