
from uuid import uuid4

from app.simulator.nnmi import send_nnmi_event


def test_nnmi_sends_and_processes_network_unreachable_event():
    unique_id = uuid4().hex[:12]
    node = f"NNMI-TEST-{unique_id}"

    result = send_nnmi_event(
        node=node,
        event_type="NETWORK_UNREACHABLE",
        severity="CRITICAL",
        message=f"NNMi detected network failure {unique_id}"
    )

    assert "error" not in result, result
    assert "event" in result
    assert "processing" in result

    event = result["event"]
    processing = result["processing"]

    assert event["message"] == "Monitoring event received successfully."
    assert event["event_id"] is not None
    assert event["source"] == "NNMI"
    assert event["node"] == node.upper()
    assert event["severity"] == "CRITICAL"
    assert event["status"] == "NEW"

    assert "incident_number" in str(processing)
