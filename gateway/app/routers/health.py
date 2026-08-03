from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.clients.dify import DifyClient
from app.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    client = DifyClient(settings)
    dify = await client.health_probe()
    subjects = settings.subjects()
    configured = sum(1 for s in subjects if s["configured"])
    return {
        "status": "ok" if dify.get("reachable") else "degraded",
        "service": settings.app_name,
        "subjects_configured": configured,
        "subjects_total": len(subjects),
        "dify": dify,
        "auth_required": bool(settings.client_keys),
    }
