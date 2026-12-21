
import re
from app.config import settings

REQUIRED_FIELDS = {
    "source",
    "node",
    "event_type",
    "severity",
    "message",
}

SUPPORTED_SOURCES = settings.SUPPORTED_SOURCES

SUPPORTED_SEVERITIES = {
    "INFO",
    "WARNING",
    "MINOR",
    "MAJOR",
    "CRITICAL"
}

SOURCE_EVENT_TYPES = {
    "OPSBRIDGE": {
        "SERVER_DOWN",
        "SERVER_RECOVERED",
        "HIGH_CPU",
        "LOW_CPU"
    },
    "NNMI": {
        "NETWORK_UNREACHABLE",
        "SERVER_RECOVERED"
    }
}


def normalize_source(source: str) -> str:
    return source.strip().upper()


def normalize_node(node: str) -> str:
    return node.strip().upper()


def normalize_event_type(event_type: str) -> str:
    return event_type.strip().upper()


def normalize_severity(severity: str) -> str:
    return severity.strip().upper()


def normalize_message(message: str) -> str:
    message = message.strip()
    message = re.sub(r"\s+", " ", message)
    return message


def normalize_event(event: dict) -> dict:
    if not isinstance(event, dict):
        raise ValueError("Event must be a dictionary.")

    missing_fields = REQUIRED_FIELDS - event.keys()

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {', '.join(sorted(missing_fields))}"
        )

    normalized = {
        "source": normalize_source(event["source"]),
        "node": normalize_node(event["node"]),
        "event_type": normalize_event_type(event["event_type"]),
        "severity": normalize_severity(event["severity"]),
        "message": normalize_message(event["message"]),
    }

    empty_fields = [
        field for field, value in normalized.items()
        if not value
    ]

    if empty_fields:
        raise ValueError(
            f"Empty required fields: {', '.join(sorted(empty_fields))}"
        )

    if normalized["source"] not in SUPPORTED_SOURCES:
        raise ValueError(
            f"Unsupported source: {normalized['source']}"
        )

    if normalized["severity"] not in SUPPORTED_SEVERITIES:
        raise ValueError(
            f"Unsupported severity: {normalized['severity']}"
        )

    allowed_event_types = SOURCE_EVENT_TYPES[
        normalized["source"]
    ]

    if normalized["event_type"] not in allowed_event_types:
        raise ValueError(
            f"Event type {normalized['event_type']} "
            f"is not supported by source {normalized['source']}."
        )

    return normalized
