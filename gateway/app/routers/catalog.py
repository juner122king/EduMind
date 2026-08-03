from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth import require_client_auth
from app.config import Settings, get_settings
from app.knowledge_store import KnowledgeStore, get_knowledge_store

router = APIRouter(tags=["catalog"])


@router.get("/catalog")
async def get_catalog(
    settings: Settings = Depends(get_settings),
    store: KnowledgeStore = Depends(get_knowledge_store),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    """Stages + subjects (including coming_soon) for the mobile home screen."""
    return {
        "stages": settings.stages(),
        "subjects": settings.subjects(),
        "index": {
            "topic_count": store.data.get("topic_count", 0),
            "practice_count": store.data.get("practice_count", 0),
            "generated_at": store.data.get("generated_at"),
            "version": store.data.get("version"),
        },
    }
