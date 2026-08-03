#!/usr/bin/env python3
"""
Configure SiliconFlow via OpenAI-API-compatible provider (custom models).

Runs inside Dify API container:
  docker exec -w /app/api -e PYTHONPATH=/app/api \\
    -e SILICONFLOW_API_KEY=sk-... docker-api-1 python /tmp/configure-siliconflow-oai.py
"""

from __future__ import annotations

import os
import sys
import traceback

API_KEY = os.environ.get("SILICONFLOW_API_KEY", "").strip()
BASE_URL = os.environ.get("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1").rstrip("/")
TENANT_ID = os.environ.get("TENANT_ID", "").strip()
PROVIDER = os.environ.get("DIFY_PROVIDER", "langgenius/openai_api_compatible/openai_api_compatible")

# EduMind picks
LLM = os.environ.get("LLM_MODEL", "Qwen/Qwen2.5-14B-Instruct")
EMBED = os.environ.get("EMBED_MODEL", "BAAI/bge-m3")
RERANK = os.environ.get("RERANK_MODEL", "BAAI/bge-reranker-v2-m3")


def main() -> int:
    if not API_KEY:
        print("Missing SILICONFLOW_API_KEY", file=sys.stderr)
        return 2

    from app import app as flask_app

    with flask_app.app_context():
        from sqlalchemy import select

        from core.db.session_factory import session_factory
        from models.account import Tenant
        from services.model_provider_service import ModelProviderService

        with session_factory.create_session() as session:
            tenant_id = TENANT_ID
            if not tenant_id:
                tenant = session.scalar(select(Tenant).limit(1))
                if not tenant:
                    print("No tenant", file=sys.stderr)
                    return 1
                tenant_id = str(tenant.id)

        print(f"tenant={tenant_id}")
        print(f"provider={PROVIDER}")
        print(f"base={BASE_URL}")
        print(f"llm={LLM} embed={EMBED} rerank={RERANK}")

        svc = ModelProviderService()

        # Try both short and full provider ids
        providers_to_try = [
            PROVIDER,
            "openai_api_compatible",
            "langgenius/openai_api_compatible/openai_api_compatible",
        ]

        provider = None
        for p in providers_to_try:
            try:
                svc._get_provider_configuration(tenant_id, p)  # type: ignore[attr-defined]
                provider = p
                print(f"using provider id: {p}")
                break
            except Exception as exc:  # noqa: BLE001
                print(f"provider {p} not found: {exc}")

        if not provider:
            print("No OpenAI-compatible provider available", file=sys.stderr)
            return 1

        models = [
            (
                "llm",
                LLM,
                {
                    "api_key": API_KEY,
                    "endpoint_url": BASE_URL,
                    "endpoint_model_name": LLM,
                    "mode": "chat",
                    "context_size": "32768",
                    "max_tokens_to_sample": "8192",
                    "function_calling_type": "no_call",
                    "stream_function_calling": "not_supported",
                    "vision_support": "no_support",
                    "stream_mode_delimiter": "\\n\\n",
                    "display_name": f"SiliconFlow {LLM}",
                },
            ),
            (
                "text-embedding",
                EMBED,
                {
                    "api_key": API_KEY,
                    "endpoint_url": BASE_URL,
                    "endpoint_model_name": EMBED,
                    "context_size": "8192",
                    "max_chunks": "1",
                    "encoding_format": "float",
                    "vision_support": "no_support",
                    "display_name": f"SiliconFlow {EMBED}",
                },
            ),
            (
                "rerank",
                RERANK,
                {
                    "api_key": API_KEY,
                    "endpoint_url": BASE_URL,
                    "endpoint_model_name": RERANK,
                    "context_size": "8192",
                    "display_name": f"SiliconFlow {RERANK}",
                },
            ),
        ]

        for model_type, model_name, creds in models:
            print(f"==> add {model_type} {model_name}")
            try:
                try:
                    svc.validate_model_credentials(
                        tenant_id=tenant_id,
                        provider=provider,
                        model_type=model_type,
                        model=model_name,
                        credentials=creds,
                    )
                    print("  validate ok")
                except Exception as exc:  # noqa: BLE001
                    print(f"  validate warning: {exc}")

                svc.create_model_credential(
                    tenant_id=tenant_id,
                    provider=provider,
                    model_type=model_type,
                    model=model_name,
                    credentials=creds,
                    credential_name=f"sf-{model_type}",
                )
                print("  credential created")
            except Exception as exc:  # noqa: BLE001
                print(f"  create failed: {exc}")
                traceback.print_exc()

            try:
                svc.update_default_model_of_model_type(
                    tenant_id=tenant_id,
                    model_type=model_type,
                    provider=provider,
                    model=model_name,
                )
                print("  default set")
            except Exception as exc:  # noqa: BLE001
                print(f"  default failed: {exc}")
                traceback.print_exc()

        print("DONE")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
