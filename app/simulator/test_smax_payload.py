
from app.integration.smax_payload import build_smax_incident_payload


def test_smax_incident_payload_contains_expected_fields():
    payload = build_smax_incident_payload(
        title="SERVER_DOWN - TEST-SERVER",
        description="The monitoring system detected a server outage.",
        severity="CRITICAL",
        node="TEST-SERVER",
        source="OPSBRIDGE",
        event_id=79
    )

    assert payload["title"] == "SERVER_DOWN - TEST-SERVER"
    assert payload["description"] == (
        "The monitoring system detected a server outage."
    )
    assert payload["priority"] == "Critical"
    assert payload["category"] == "Infrastructure"
    assert payload["subcategory"] == "Monitoring"
    assert payload["source"] == "OPSBRIDGE"
    assert payload["affected_ci"] == "TEST-SERVER"
    assert payload["external_event_id"] == "79"
    assert payload["status"] == "Open"
    assert "created_at" in payload
