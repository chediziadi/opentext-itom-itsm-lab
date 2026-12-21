from datetime import datetime, timezone


def build_smax_incident_payload(
    title: str,
    description: str,
    severity: str,
    node: str,
    source: str,
    event_id: int
):
    priority_mapping = {
        "LOW": "Low",
        "MEDIUM": "Medium",
        "HIGH": "High",
        "CRITICAL": "Critical"
    }

    return {
        "title": title,
        "description": description,
        "priority": priority_mapping.get(
            severity,
            "Medium"
        ),
        "category": "Infrastructure",
        "subcategory": "Monitoring",
        "source": source,
        "affected_ci": node,
        "external_event_id": str(event_id),
        "status": "Open",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }