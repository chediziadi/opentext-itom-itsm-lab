
from pydantic import BaseModel, Field


class MonitoringEventCreate(BaseModel):
    source: str = Field(min_length=1, max_length=50)
    node: str = Field(min_length=1, max_length=100)
    event_type: str = Field(min_length=1, max_length=100)
    severity: str = Field(min_length=1, max_length=50)
    message: str = Field(min_length=1, max_length=2000)
