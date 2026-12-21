import requests

from app.config import settings
from app.integration.smax_payload import (
    build_smax_incident_payload
)


SMAX_API_URL = getattr(
    settings,
    "SMAX_API_URL",
    "http://127.0.0.1:8000/smax"
)

def create_smax_incident(
    title: str,
    description: str,
    severity: str,
    node: str,
    source: str,
    event_id: int
):
    payload = build_smax_incident_payload(
        title=title,
        description=description,
        severity=severity,
        node=node,
        source=source,
        event_id=event_id
    )

    try:
        response = requests.post(
            f"{SMAX_API_URL}/incidents",
            json=payload,
            timeout=10
        )

        if response.status_code == 409:
            return {
                "success": False,
                "duplicate": True,
                "message": "SMAX incident already exists.",
                "external_event_id": str(event_id)
            }

        response.raise_for_status()

        return {
            "success": True,
            "duplicate": False,
            "data": response.json()
        }

    except requests.RequestException as exc:
        return {
            "success": False,
            "duplicate": False,
            "error": str(exc)
        }