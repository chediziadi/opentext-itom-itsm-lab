
from uuid import uuid4

from app.simulator.opsbridge import send_opsbridge_event
from app.simulator.nnmi import send_nnmi_event


def test_cross_source_priority_escalation():
    unique_id = uuid4().hex[:12]
    node = f"ESCALATION-TEST-{unique_id}"

    opsbridge_result = send_opsbridge_event(
        node=node,
        event_type="SERVER_DOWN",
        severity="MAJOR",
        message=f"Server failure detected {unique_id}"
    )

    assert "error" not in opsbridge_result, opsbridge_result
    assert "incident_number" in str(opsbridge_result)

    nnmi_result = send_nnmi_event(
        node=node,
        event_type="NETWORK_UNREACHABLE",
        severity="CRITICAL",
        message=f"Critical network failure detected {unique_id}"
    )

    assert "error" not in nnmi_result, nnmi_result

    processing_result = nnmi_result["processing"]

    assert "correlated" in str(processing_result).lower()
    assert "critical" in str(processing_result).lower()
