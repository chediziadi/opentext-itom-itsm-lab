
from uuid import uuid4

from app.simulator.opsbridge import send_opsbridge_event


def test_server_recovery_resolves_incident():
    unique_id = uuid4().hex[:12]
    node = f"RECOVERY-TEST-{unique_id}"

    failure_result = send_opsbridge_event(
        node=node,
        event_type="SERVER_DOWN",
        severity="CRITICAL",
        message=f"Server is down {unique_id}"
    )

    assert "error" not in failure_result, failure_result
    assert "event" in failure_result
    assert "processing" in failure_result

    recovery_result = send_opsbridge_event(
        node=node,
        event_type="SERVER_RECOVERED",
        severity="INFO",
        message=f"Server has recovered {unique_id}"
    )

    assert "error" not in recovery_result, recovery_result
    assert "event" in recovery_result
    assert "processing" in recovery_result

    processing_result = recovery_result["processing"]

    assert "resolved" in str(processing_result).lower()
