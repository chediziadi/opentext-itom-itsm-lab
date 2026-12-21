
import json
import uuid

from app.models import IntegrationAudit
from app.integration.audit_service import record_audit


def test_record_audit_persists_correctly(db):
    audit = record_audit(
        db=db,
        action="AUDIT_TEST",
        resource_type="SYSTEM",
        resource_id=f"TEST-{uuid.uuid4().hex[:8]}",
        actor="INTEGRATION_ENGINE",
        outcome="SUCCESS",
        details={
            "message": "Centralized audit service test."
        }
    )

    db.commit()
    db.refresh(audit)

    saved_audit = db.get(IntegrationAudit, audit.id)

    assert saved_audit is not None
    assert saved_audit.action == "AUDIT_TEST"
    assert saved_audit.resource_type == "SYSTEM"
    assert saved_audit.actor == "INTEGRATION_ENGINE"
    assert saved_audit.outcome == "SUCCESS"

    assert json.loads(saved_audit.details)["message"] == (
        "Centralized audit service test."
    )
