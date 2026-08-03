from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import require_client_auth
from app.knowledge_store import KnowledgeStore, get_knowledge_store

router = APIRouter(tags=["topics"])


@router.get("/topics")
async def list_topics(
    subject: str | None = Query(default=None, description="math | chinese | ..."),
    stage: str | None = Query(default=None, description="primary | junior | senior"),
    topic_type: str | None = Query(
        default=None,
        alias="type",
        description="knowledge | example | exam",
    ),
    chapter: str | None = Query(default=None),
    q: str | None = Query(default=None, description="title/author search"),
    store: KnowledgeStore = Depends(get_knowledge_store),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    topics = store.list_topics(
        subject=subject,
        stage=stage,
        topic_type=topic_type,
        chapter=chapter,
        q=q,
    )
    chapters = store.chapters(subject=subject, stage=stage)
    return {
        "count": len(topics),
        "chapters": chapters,
        "topics": topics,
    }


@router.get("/topics/{topic_id}")
async def get_topic(
    topic_id: str,
    store: KnowledgeStore = Depends(get_knowledge_store),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    detail = store.get_topic_detail(topic_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="topic not found")
    return detail


@router.get("/practices")
async def list_practices(
    subject: str | None = Query(default=None),
    stage: str | None = Query(default=None),
    topic_id: str | None = Query(default=None),
    store: KnowledgeStore = Depends(get_knowledge_store),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    practices = store.list_practices(subject=subject, stage=stage, topic_id=topic_id)
    return {"count": len(practices), "practices": practices}
