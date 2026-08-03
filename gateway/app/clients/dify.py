from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import Settings, SubjectId


class DifyError(Exception):
    def __init__(self, status_code: int, message: str, body: str = "") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.body = body


class DifyClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base = settings.dify_api_base.rstrip("/")

    def _headers(self, subject: SubjectId) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.settings.app_key_for(subject)}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def health_probe(self) -> dict[str, Any]:
        """Best-effort reachability check against Dify API base."""
        url = self.base
        # /v1 has no public health; try a lightweight invalid call pattern via root strip
        probe_url = self.base.rsplit("/v1", 1)[0] + "/health" if "/v1" in self.base else self.base
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(probe_url)
                return {
                    "reachable": resp.status_code < 500,
                    "status_code": resp.status_code,
                    "probe_url": probe_url,
                }
        except httpx.HTTPError as exc:
            return {
                "reachable": False,
                "error": str(exc),
                "probe_url": probe_url,
            }

    async def get_parameters(self, subject: SubjectId, user: str) -> dict[str, Any]:
        url = f"{self.base}/parameters"
        params = {"user": user}
        async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
            resp = await client.get(url, headers=self._headers(subject), params=params)
            if resp.status_code >= 400:
                raise DifyError(resp.status_code, "Dify parameters failed", resp.text)
            return resp.json()

    async def chat_blocking(
        self,
        subject: SubjectId,
        *,
        query: str,
        user: str,
        conversation_id: str | None,
        inputs: dict[str, Any] | None,
    ) -> dict[str, Any]:
        payload = self._chat_payload(
            query=query,
            user=user,
            conversation_id=conversation_id,
            inputs=inputs,
            response_mode="blocking",
        )
        url = f"{self.base}/chat-messages"
        async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
            resp = await client.post(url, headers=self._headers(subject), json=payload)
            if resp.status_code >= 400:
                raise DifyError(resp.status_code, "Dify chat failed", resp.text)
            data = resp.json()
            data["subject"] = subject
            return data

    async def chat_streaming(
        self,
        subject: SubjectId,
        *,
        query: str,
        user: str,
        conversation_id: str | None,
        inputs: dict[str, Any] | None,
    ) -> AsyncIterator[dict[str, Any]]:
        payload = self._chat_payload(
            query=query,
            user=user,
            conversation_id=conversation_id,
            inputs=inputs,
            response_mode="streaming",
        )
        url = f"{self.base}/chat-messages"
        timeout = httpx.Timeout(self.settings.request_timeout_seconds, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream(
                "POST",
                url,
                headers={**self._headers(subject), "Accept": "text/event-stream"},
                json=payload,
            ) as resp:
                if resp.status_code >= 400:
                    body = await resp.aread()
                    raise DifyError(
                        resp.status_code,
                        "Dify chat stream failed",
                        body.decode("utf-8", errors="replace"),
                    )
                async for event in self._iter_sse(resp):
                    event.setdefault("subject", subject)
                    yield event

    @staticmethod
    def _chat_payload(
        *,
        query: str,
        user: str,
        conversation_id: str | None,
        inputs: dict[str, Any] | None,
        response_mode: str,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "inputs": inputs or {},
            "query": query,
            "user": user,
            "response_mode": response_mode,
        }
        if conversation_id:
            payload["conversation_id"] = conversation_id
        return payload

    @staticmethod
    async def _iter_sse(resp: httpx.Response) -> AsyncIterator[dict[str, Any]]:
        buffer = ""
        async for chunk in resp.aiter_text():
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip("\r")
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data or data == "[DONE]":
                    continue
                try:
                    yield json.loads(data)
                except json.JSONDecodeError:
                    yield {"event": "raw", "data": data}
