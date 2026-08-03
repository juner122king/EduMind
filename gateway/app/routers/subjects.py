from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth import require_client_auth
from app.config import Settings, get_settings

router = APIRouter(tags=["subjects"])


@router.get("/subjects")
async def list_subjects(
    settings: Settings = Depends(get_settings),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    return {"subjects": settings.subjects()}
