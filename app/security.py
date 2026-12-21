
import secrets

from fastapi import Security, HTTPException, Depends
from fastapi.security import APIKeyHeader

from app.config import settings

api_key_header = APIKeyHeader(
    name="X-API-Key",
    scheme_name="ApiKeyAuth",
    description="Enter your integration API key.",
    auto_error=False
)


def get_current_role(
    api_key: str = Security(api_key_header)
):
    admin_key = settings.API_KEY

    monitoring_key = getattr(
        settings,
        "MONITORING_API_KEY",
        "local-monitoring-api-key-change-me"
    )

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key."
        )

    if secrets.compare_digest(api_key, admin_key):
        return "ADMIN"

    if secrets.compare_digest(api_key, monitoring_key):
        return "MONITORING"

    raise HTTPException(
        status_code=401,
        detail="Invalid API key."
    )


def require_roles(*allowed_roles):
    def role_checker(
        current_role: str = Depends(get_current_role)
    ):
        if current_role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions."
            )

        return current_role

    return role_checker


def verify_api_key(
    current_role: str = Depends(get_current_role)
):
    return current_role
