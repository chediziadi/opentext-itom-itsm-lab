import json
from typing import Optional

from sqlalchemy.orm import Session

from app.models import IntegrationAudit


def record_audit(
    db: Session,
    action: str,
    resource_type: str,
    actor: str,
    outcome: str,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None
):
    audit = IntegrationAudit(
        action=action.upper(),
        resource_type=resource_type.upper(),
        resource_id=(
            str(resource_id)
            if resource_id is not None
            else None
        ),
        actor=actor,
        outcome=outcome.upper(),
        details=(
            json.dumps(details, default=str)
            if details is not None
            else None
        )
    )

    db.add(audit)

    return audit