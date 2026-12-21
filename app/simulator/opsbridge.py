import os
import requests

from app.config import settings


INTEGRATION_API_URL = os.getenv(
    "INTEGRATION_API_URL",
    "http://127.0.0.1:8000"
)

API_HEADERS = {
    "X-API-Key": settings.API_KEY
}


def send_opsbridge_event(
    node: str,
    event_type: str,
    severity: str,
    message: str
):
    payload = {
        "source": "OPSBRIDGE",
        "node": node,
        "event_type": event_type,
        "severity": severity,
        "message": message
    }

    try:
        response = requests.post(
            f"{INTEGRATION_API_URL}/events/",
            json=payload,
            headers=API_HEADERS,
            timeout=10
        )

        response.raise_for_status()
        event_result = response.json()

        event_id = event_result["event_id"]

        processing_response = requests.post(
            f"{INTEGRATION_API_URL}/integration/process/{event_id}",
            headers=API_HEADERS,
            timeout=10
        )

        processing_response.raise_for_status()

        return {
            "event": event_result,
            "processing": processing_response.json()
        }

    except requests.RequestException as exc:
        return {
            "error": str(exc)
        }