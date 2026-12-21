
import json
import sys
import uuid

import requests
from sqlalchemy import and_, or_

from app.config import settings
from app.database import SessionLocal
from app.models import (
    MonitoringEvent,
    Incident,
    IncidentEvent,
    IntegrationAudit
)
from app.simulator.opsbridge import send_opsbridge_event


def print_section(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def run_demo():
    node = f"DEMO-SERVER-{uuid.uuid4().hex[:8].upper()}"

    print_section("OPENTEXT ITOM-ITSM INTEGRATION DEMO")

    print(f"Monitoring source : OPSBRIDGE")
    print(f"Node              : {node}")
    print(f"Event type        : SERVER_DOWN")
    print(f"Severity          : CRITICAL")

    # STEP 1: SEND OPSBRIDGE EVENT

    print_section("STEP 1 - OPSBRIDGE EVENT")

    result = send_opsbridge_event(
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message="Demo: Critical server outage detected."
    )

    if "error" in result:
        print("ERROR:", result["error"])
        return False

    event_result = result["event"]
    processing_result = result["processing"]

    print("Event submitted successfully.")
    print(json.dumps(event_result, indent=4, default=str))

    if "error" in processing_result:
        print("PROCESSING FAILED:")
        print(json.dumps(processing_result, indent=4))
        return False

    print_section("STEP 2 - INTEGRATION PROCESSING")

    print(json.dumps(
        processing_result,
        indent=4,
        default=str
    ))

    incident_number = processing_result.get("incident_number")

    if not incident_number:
        print("No new incident was returned.")
        print("The event may have been correlated or ignored.")
        return False

    # STEP 3: VERIFY LOCAL DATABASE

    db = SessionLocal()

    try:
        event = db.query(MonitoringEvent).filter(
            MonitoringEvent.node == node
        ).order_by(
            MonitoringEvent.id.desc()
        ).first()

        incident = db.query(Incident).filter(
            Incident.incident_number == incident_number
        ).first()

        if not event or not incident:
            print("ERROR: Local event or incident not found.")
            return False

        linked_events = (
            db.query(MonitoringEvent)
            .join(
                IncidentEvent,
                MonitoringEvent.id == IncidentEvent.event_id
            )
            .filter(
                IncidentEvent.incident_id == incident.id
            )
            .all()
        )

        print_section("STEP 3 - LOCAL INCIDENT")

        print(f"Incident number   : {incident.incident_number}")
        print(f"Title             : {incident.title}")
        print(f"Priority          : {incident.severity}")
        print(f"Status            : {incident.status}")
        print(f"Source event ID   : {incident.source_event_id}")
        print(f"Linked events     : {len(linked_events)}")
        print(f"Event status      : {event.status}")

        # STEP 4: VERIFY SMAX SIMULATOR

        print_section("STEP 4 - SMAX SYNCHRONIZATION")

        print(f"Sync status       : {incident.smax_sync_status}")
        print(f"SMAX incident ID  : {incident.smax_incident_id}")
        print(f"Sync attempts     : {incident.smax_sync_attempts}")

        api_url = settings.SMAX_API_URL.rstrip("/")

        response = requests.get(
            f"{api_url}/incidents",
            timeout=10
        )
        response.raise_for_status()

        smax_data = response.json()

        smax_incidents = smax_data.get("incidents", [])

        matching_smax = next(
            (
                item for item in smax_incidents
                if item.get("smax_number") == incident.smax_incident_id
            ),
            None
        )

        if matching_smax:
            print("SMAX record       : VERIFIED")
            print("SMAX number       :", matching_smax["smax_number"])
            print("SMAX title        :", matching_smax["title"])
            print("External event ID :", matching_smax["external_event_id"])
        else:
            print("SMAX record       : NOT FOUND")

        # STEP 5: DISPLAY AUDIT HISTORY

        print_section("STEP 5 - INTEGRATION AUDIT HISTORY")

        audit_records = db.query(IntegrationAudit).filter(
            or_(
               and_(
                   IntegrationAudit.resource_type == "EVENT",
                   IntegrationAudit.resource_id == str(event.id)
               ),
               and_(
                   IntegrationAudit.resource_type == "INCIDENT",
                   IntegrationAudit.resource_id == str(incident.id)
               )
            )
        ).order_by(
            IntegrationAudit.id.asc()
        ).all()

        for audit in audit_records:
            print(
                f"[{audit.created_at}] "
                f"{audit.action} | "
                f"{audit.resource_type} | "
                f"{audit.outcome}"
            )

            if audit.details:
                print("Details:", audit.details)

        # STEP 6: FINAL RESULT

        print_section("DEMO VERIFICATION")

        checks = {
            "Event processed": event.status == "PROCESSED",
            "Local incident created": incident is not None,
            "Incident priority critical": incident.severity == "CRITICAL",
            "Incident status open": incident.status == "OPEN",
            "Event linked to incident": len(linked_events) >= 1,
            "SMAX synchronization successful": (
                incident.smax_sync_status == "SYNCED"
            ),
            "SMAX record verified": matching_smax is not None,
        }

        for description, passed in checks.items():
            print(
                f"[{'PASS' if passed else 'FAIL'}] {description}"
            )

        success = all(checks.values())

        print_section(
            "DEMO RESULT: SUCCESS" if success
            else "DEMO RESULT: INCOMPLETE"
        )

        print(f"Local incident : {incident.incident_number}")
        print(f"SMAX incident  : {incident.smax_incident_id}")

        return success

    finally:
        db.close()


if __name__ == "__main__":
    try:
        success = run_demo()
        sys.exit(0 if success else 1)

    except Exception as exc:
        print("\nDEMO FAILED:", str(exc))
        sys.exit(1)
