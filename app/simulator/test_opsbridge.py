
from uuid import uuid4

from app.simulator.opsbridge import send_opsbridge_event


def test_opsbridge_sends_and_processes_server_down_event():
    unique_id = uuid4().hex[:12]
    node = f"OPSBRIDGE-TEST-{unique_id}"

    result = send_opsbridge_event(
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=f"OpsBridge detected server failure {unique_id}"
    )

    assert "error" not in result, result
    assert "event" in result
    assert "processing" in result

    event = result["event"]
    processing = result["processing"]

    assert event["message"] == "Monitoring event received successfully."
    assert event["event_id"] is not None
    assert event["source"] == "OPSBRIDGE"
    assert event["node"] == node.upper()
    assert event["severity"] == "CRITICAL"
    assert event["status"] == "NEW"

    assert "incident_number" in str(processing)
