"""Health check schemas."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class SubsystemHealth(BaseModel):
    """Readiness status for an external or internal subsystem."""

    name: str
    mode: Literal["mock", "unconfigured", "ready"]
    detail: str


class HealthResponse(BaseModel):
    """Response payload for GET /health and GET /api/v1/health."""

    status: Literal["ok", "degraded"] = "ok"
    service: str = "ForgeVoice"
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    subsystems: list[SubsystemHealth] = Field(default_factory=list)
