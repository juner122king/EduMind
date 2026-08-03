from __future__ import annotations

import json
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.auth import require_client_auth
from app.clients.dify import DifyClient, DifyError
from app.config import Settings, SubjectId, get_settings

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    subject: SubjectId = Field(..., description="math | chinese")
    query: str = Field(..., min_length=1, max_length=8000)
    user: str = Field(..., min_length=1, max_length=128, description="Stable end-user id")
    conversation_id: str | None = Field(default=None)
    response_mode: Literal["streaming", "blocking"] = "streaming"
    inputs: dict[str, Any] = Field(default_factory=dict)


def _map_dify_http_error(exc: DifyError) -> HTTPException:
    detail: Any
    try:
        detail = json.loads(exc.body) if exc.body else exc.message
    except json.JSONDecodeError:
        detail = {"message": exc.message, "body": exc.body}
    code = exc.status_code if 400 <= exc.status_code < 600 else 502
    return HTTPException(status_code=code, detail=detail)


@router.get("/parameters")
async def get_parameters(
    subject: SubjectId = Query(...),
    user: str = Query(default="anonymous", min_length=1, max_length=128),
    settings: Settings = Depends(get_settings),
    _auth: str | None = Depends(require_client_auth),
) -> dict[str, Any]:
    try:
        settings.app_key_for(subject)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    client = DifyClient(settings)
    try:
        data = await client.get_parameters(subject, user=user)
    except DifyError as exc:
        raise _map_dify_http_error(exc) from exc
    data["subject"] = subject
    return data


@router.post("/chat")
async def chat(
    body: ChatRequest,
    settings: Settings = Depends(get_settings),
    _auth: str | None = Depends(require_client_auth),
) -> Any:
    try:
        settings.app_key_for(body.subject)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    client = DifyClient(settings)

    if body.response_mode == "blocking":
        try:
            return await client.chat_blocking(
                body.subject,
                query=body.query,
                user=body.user,
                conversation_id=body.conversation_id,
                inputs=body.inputs,
            )
        except DifyError as exc:
            raise _map_dify_http_error(exc) from exc

    async def event_stream():
        try:
            async for event in client.chat_streaming(
                body.subject,
                query=body.query,
                user=body.user,
                conversation_id=body.conversation_id,
                inputs=body.inputs,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except DifyError as exc:
            err = {
                "event": "error",
                "status": exc.status_code,
                "message": exc.message,
                "body": exc.body,
                "subject": body.subject,
            }
            yield f"data: {json.dumps(err, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
