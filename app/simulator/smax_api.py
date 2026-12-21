from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone


router = APIRouter(
    prefix="/smax",
    tags=["SMAX Simulator"]
)


class SMAXIncidentCreate(BaseModel):
    title: str
    description: str
    priority: str
    category: str
    subcategory: str
    source: str
    affected_ci: str
    external_event_id: str
    status: str = "Open"
    created_at: Optional[str] = None


SIMULATED_INCIDENTS = []


@router.post("/incidents")
def create_smax_incident(
    payload: SMAXIncidentCreate
):
    for incident in SIMULATED_INCIDENTS:
        if incident["external_event_id"] == payload.external_event_id:
            raise HTTPException(
                status_code=409,
                detail="Incident already exists for this event."
            )

    incident = payload.model_dump()

    incident["id"] = len(SIMULATED_INCIDENTS) + 1
    incident["smax_number"] = (
        f"SMAX-INC-{incident['id']:06d}"
    )

    if not incident["created_at"]:
        incident["created_at"] = datetime.now(
            timezone.utc
        ).isoformat()

    SIMULATED_INCIDENTS.append(incident)

    return {
        "message": "SMAX incident created successfully.",
        "incident": incident
    }


@router.get("/incidents")
def list_smax_incidents():
    return {
        "total": len(SIMULATED_INCIDENTS),
        "incidents": SIMULATED_INCIDENTS
    }