
from datetime import datetime, timezone
from uuid import uuid4

from app.simulator.opsbridge import send_opsbridge_event
from app.simulator.nnmi import send_nnmi_event


def test_cross_source_events_are_correlated():
    unique_id = uuid4().hex[:12]
    node = f"CORRELATION-TEST-{unique_id}"

    opsbridge_result = send_opsbridge_event(
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=f"OpsBridge detected server failure {unique_id}"
    )

    assert "error" not in opsbridge_result, opsbridge_result
    assert "event" in opsbridge_result
    assert "processing" in opsbridge_result

    nnmi_result = send_nnmi_event(
        node=node,
        event_type="NETWORK_UNREACHABLE",
        severity="MAJOR",
        message=f"NNMi detected network failure {unique_id}"
    )

    assert "error" not in nnmi_result, nnmi_result
    assert "event" in nnmi_result
    assert "processing" in nnmi_result

    processing_result = nnmi_result["processing"]

    assert (
        "correlated" in str(processing_result).lower()
        or "incident_number" in str(processing_result).lower()
    )
