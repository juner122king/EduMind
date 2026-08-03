#!/usr/bin/env python3
"""Insert SiliconFlow credential without remote validate (rate-limit bypass)."""

from __future__ import annotations

import json
import os
import sys

API_KEY = os.environ["SILICONFLOW_API_KEY"].strip()
TENANT_ID = os.environ.get("TENANT_ID", "73c4e8c3-44d6-47f6-92ba-39cc2be0f81c")
PROVIDER = "langgenius/siliconflow/siliconflow"


def main() -> int:
    from app import app as flask_app

    with flask_app.app_context():
        from sqlalchemy import select

        from core.helper import encrypter
        from extensions.ext_database import db
        from models.provider import Provider, ProviderCredential, ProviderType, TenantDefaultModel
        from sqlalchemy.orm import Session

        encrypted_api_key = encrypter.encrypt_token(TENANT_ID, API_KEY)
        config = {
            "api_key": encrypted_api_key,
            "use_international_endpoint": "false",
        }

        with Session(db.engine) as session:
            existing = session.scalar(
                select(ProviderCredential).where(
                    ProviderCredential.tenant_id == TENANT_ID,
                    ProviderCredential.provider_name == PROVIDER,
                    ProviderCredential.credential_name == "siliconflow-edumind",
                )
            )
            if existing:
                existing.encrypted_config = json.dumps(config)
                cred = existing
                print(f"updated credential id={cred.id}")
            else:
                cred = ProviderCredential(
                    tenant_id=TENANT_ID,
                    provider_name=PROVIDER,
                    encrypted_config=json.dumps(config),
                    credential_name="siliconflow-edumind",
                )
                session.add(cred)
                session.flush()
                print(f"created credential id={cred.id}")

            provider = session.scalar(
                select(Provider).where(
                    Provider.tenant_id == TENANT_ID,
                    Provider.provider_name == PROVIDER,
                    Provider.provider_type == ProviderType.CUSTOM.value,
                )
            )
            if not provider:
                provider = Provider(
                    tenant_id=TENANT_ID,
                    provider_name=PROVIDER,
                    provider_type=ProviderType.CUSTOM.value,
                    is_valid=True,
                    credential_id=cred.id,
                )
                session.add(provider)
                print("created provider row")
            else:
                provider.is_valid = True
                provider.credential_id = cred.id
                print("updated provider row")

            # defaults
            for model_type, model_name in (
                ("llm", "Qwen/Qwen2.5-14B-Instruct"),
                ("text-embedding", "BAAI/bge-m3"),
                ("rerank", "BAAI/bge-reranker-v2-m3"),
            ):
                row = session.scalar(
                    select(TenantDefaultModel).where(
                        TenantDefaultModel.tenant_id == TENANT_ID,
                        TenantDefaultModel.model_type == model_type,
                    )
                )
                if row:
                    row.provider_name = PROVIDER
                    row.model_name = model_name
                else:
                    session.add(
                        TenantDefaultModel(
                            tenant_id=TENANT_ID,
                            provider_name=PROVIDER,
                            model_name=model_name,
                            model_type=model_type,
                        )
                    )
                print(f"default {model_type}={model_name}")

            session.commit()

        # clear redis cache if any
        try:
            from core.provider_manager import ProviderManager

            ProviderManager.invalidate_configurations_cache(TENANT_ID)
            print("cache invalidated")
        except Exception as exc:  # noqa: BLE001
            print("cache invalidate note", exc)

        print("DONE")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
