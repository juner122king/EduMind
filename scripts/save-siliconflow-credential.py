#!/usr/bin/env python3
"""Save SiliconFlow API key after plugin is installed. Retry on 503."""

from __future__ import annotations

import os
import sys
import time
import traceback

API_KEY = os.environ["SILICONFLOW_API_KEY"].strip()
TENANT_ID = os.environ.get("TENANT_ID", "73c4e8c3-44d6-47f6-92ba-39cc2be0f81c")
PROVIDER = "langgenius/siliconflow/siliconflow"
LLM = "Qwen/Qwen2.5-14B-Instruct"
EMBED = "BAAI/bge-m3"
RERANK = "BAAI/bge-reranker-v2-m3"


def main() -> int:
    from app import app as flask_app

    with flask_app.app_context():
        from services.model_provider_service import ModelProviderService

        svc = ModelProviderService()
        creds = {"api_key": API_KEY, "use_international_endpoint": "false"}

        for attempt in range(1, 8):
            print(f"==> create credential attempt {attempt}")
            try:
                svc.create_provider_credential(
                    tenant_id=TENANT_ID,
                    provider=PROVIDER,
                    credentials=creds,
                    credential_name="siliconflow-edumind",
                )
                print("credential saved")
                break
            except Exception as exc:
                print(f"failed: {exc}")
                traceback.print_exc()
                time.sleep(min(5 * attempt, 30))
        else:
            print("could not save credential", file=sys.stderr)
            return 1

        try:
            svc.switch_preferred_provider(
                tenant_id=TENANT_ID,
                provider=PROVIDER,
                preferred_provider_type="custom",
            )
            print("preferred=custom")
        except Exception as exc:
            print("switch preferred", exc)

        for mt, mn in (("llm", LLM), ("text-embedding", EMBED), ("rerank", RERANK)):
            try:
                svc.update_default_model_of_model_type(
                    tenant_id=TENANT_ID, model_type=mt, provider=PROVIDER, model=mn
                )
                print("default", mt, mn)
            except Exception as exc:
                print("default fail", mt, exc)

        # quick live embedding test via SiliconFlow
        import json
        import urllib.request

        body = json.dumps({"model": EMBED, "input": "静夜思", "encoding_format": "float"}).encode()
        req = urllib.request.Request(
            "https://api.siliconflow.cn/v1/embeddings",
            data=body,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode())
            dim = len(data["data"][0]["embedding"])
            print(f"embedding live test ok dim={dim}")
        except Exception as exc:
            print("embedding live test failed", exc)

        print("DONE")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
