
from uuid import uuid4

from app.models import IntegrationAudit
from app.integration.audit_service import record_audit


def test_audit_record_is_removed_after_rollback(db):
    resource_id = f"ROLLBACK-{uuid4().hex}"

    record_audit(
        db=db,
        action="ROLLBACK_TEST",
        resource_type="SYSTEM",
        resource_id=resource_id,
        actor="INTEGRATION_ENGINE",
        outcome="SUCCESS",
        details={
            "message": "Testing audit transaction rollback."
        }
    )

    db.flush()

    count_before = db.query(IntegrationAudit).filter(
        IntegrationAudit.resource_id == resource_id
    ).count()

    assert count_before == 1

    db.rollback()

    count_after = db.query(IntegrationAudit).filter(
        IntegrationAudit.resource_id == resource_id
    ).count()

    assert count_after == 0
