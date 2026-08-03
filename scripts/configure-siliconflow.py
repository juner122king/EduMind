#!/usr/bin/env python3
"""
Configure SiliconFlow provider + default models inside Dify API container.

Run:
  docker compose exec -T api python /tmp/configure-siliconflow.py

Env:
  SILICONFLOW_API_KEY=sk-...
  TENANT_ID=... (optional, auto-detect first tenant)
"""

from __future__ import annotations

import os
import sys
import traceback

API_KEY = os.environ.get("SILICONFLOW_API_KEY", "").strip()
TENANT_ID = os.environ.get("TENANT_ID", "").strip()
PROVIDER = os.environ.get("DIFY_PROVIDER", "langgenius/siliconflow/siliconflow")

# Model choices for EduMind Chinese education RAG (quality / cost / latency)
LLM_MODEL = os.environ.get("LLM_MODEL", "Qwen/Qwen2.5-14B-Instruct")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-m3")
RERANK_MODEL = os.environ.get("RERANK_MODEL", "BAAI/bge-reranker-v2-m3")


def main() -> int:
    if not API_KEY:
        print("Missing SILICONFLOW_API_KEY", file=sys.stderr)
        return 2

    # Ensure Flask app context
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
                    print("No tenant found", file=sys.stderr)
                    return 1
                tenant_id = str(tenant.id)
            print(f"tenant_id={tenant_id}")
            print(f"provider={PROVIDER}")
            print(f"llm={LLM_MODEL}")
            print(f"embedding={EMBED_MODEL}")
            print(f"rerank={RERANK_MODEL}")

            svc = ModelProviderService()
            credentials = {
                "api_key": API_KEY,
                "use_international_endpoint": "false",
            }

            print("==> validate credentials")
            try:
                svc.validate_provider_credentials(
                    tenant_id=tenant_id,
                    provider=PROVIDER,
                    credentials=credentials,
                )
                print("validate ok")
            except Exception as exc:  # noqa: BLE001
                print(f"validate warning (continue): {exc}")
                traceback.print_exc()

            print("==> create provider credential")
            try:
                svc.create_provider_credential(
                    tenant_id=tenant_id,
                    provider=PROVIDER,
                    credentials=credentials,
                    credential_name="siliconflow-edumind",
                )
                print("credential created")
            except Exception as exc:  # noqa: BLE001
                # may already exist — try listing path
                print(f"create credential note: {exc}")
                traceback.print_exc()

            # Prefer custom provider type if needed
            try:
                svc.switch_preferred_provider(
                    tenant_id=tenant_id,
                    provider=PROVIDER,
                    preferred_provider_type="custom",
                )
                print("preferred provider=custom")
            except Exception as exc:  # noqa: BLE001
                print(f"switch preferred note: {exc}")

            for model_type, model in (
                ("llm", LLM_MODEL),
                ("text-embedding", EMBED_MODEL),
                ("rerank", RERANK_MODEL),
            ):
                print(f"==> default {model_type} -> {model}")
                try:
                    svc.update_default_model_of_model_type(
                        tenant_id=tenant_id,
                        model_type=model_type,
                        provider=PROVIDER,
                        model=model,
                    )
                    print(f"  set ok")
                except Exception as exc:  # noqa: BLE001
                    print(f"  default model failed: {exc}")
                    traceback.print_exc()

            print("DONE")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
