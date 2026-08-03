#!/usr/bin/env python3
"""Install SiliconFlow plugin package + configure models (run in Dify API container)."""

from __future__ import annotations

import os
import sys
import time
import traceback
from pathlib import Path

API_KEY = os.environ["SILICONFLOW_API_KEY"].strip()
BASE_URL = os.environ.get("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1").rstrip("/")
TENANT_ID = os.environ.get("TENANT_ID", "73c4e8c3-44d6-47f6-92ba-39cc2be0f81c")

# Prefer native siliconflow package; fallback openai compatible package on disk
PKG_CANDIDATES = [
    Path("/app/storage/plugin_packages/langgenius"),  # may not mount
    Path("/opt/edumind/dify/docker/volumes/plugin_daemon/plugin_packages/langgenius"),
]

LLM = "Qwen/Qwen2.5-14B-Instruct"
EMBED = "BAAI/bge-m3"
RERANK = "BAAI/bge-reranker-v2-m3"


def find_pkg(prefix: str) -> Path | None:
    # Also search common mount
    search_roots = [
        Path("/app/api"),
        Path("/tmp"),
    ]
    # Host volume is not in api container; packages will be passed via /tmp
    for root in search_roots:
        if not root.exists():
            continue
        for p in root.glob(f"{prefix}*"):
            if p.is_file() and p.stat().st_size > 1000:
                return p
    # explicit env
    env_path = os.environ.get("PLUGIN_PKG_PATH", "")
    if env_path and Path(env_path).is_file():
        return Path(env_path)
    return None


def main() -> int:
    from app import app as flask_app

    with flask_app.app_context():
        from core.plugin.plugin_service import PluginService
        from services.model_provider_service import ModelProviderService

        pkg_path = find_pkg("siliconflow")
        if not pkg_path:
            pkg_path = Path(os.environ.get("PLUGIN_PKG_PATH", "/tmp/siliconflow.difypkg"))
        if not pkg_path.is_file():
            print(f"package not found: {pkg_path}", file=sys.stderr)
            return 2

        print(f"package={pkg_path} size={pkg_path.stat().st_size}")
        pkg = pkg_path.read_bytes()

        print("==> upload pkg")
        try:
            decoded = PluginService.upload_pkg(TENANT_ID, pkg, verify_signature=False)
            print("uploaded", decoded)
            ident = getattr(decoded, "unique_identifier", None) or getattr(decoded, "plugin_unique_identifier", None)
            if not ident and isinstance(decoded, dict):
                ident = decoded.get("unique_identifier") or decoded.get("plugin_unique_identifier")
            # PluginDecodeResponse fields
            if hasattr(decoded, "unique_identifier"):
                ident = decoded.unique_identifier
            print("identifier", ident)
        except Exception as exc:
            print("upload failed", exc)
            traceback.print_exc()
            # try marketplace style identifier from filename
            name = pkg_path.name
            ident = f"langgenius/{name}" if not name.startswith("langgenius/") else name
            print("fallback identifier", ident)

        if not ident:
            print("no identifier", file=sys.stderr)
            return 1

        print("==> install local pkg")
        try:
            task = PluginService.install_from_local_pkg(TENANT_ID, [ident])
            print("install task", task)
        except Exception as exc:
            print("install failed", exc)
            traceback.print_exc()

        # wait a bit for plugin to become available
        for i in range(12):
            time.sleep(5)
            try:
                svc = ModelProviderService()
                # try provider ids
                for provider in (
                    "langgenius/siliconflow/siliconflow",
                    "siliconflow",
                    "langgenius/openai_api_compatible/openai_api_compatible",
                    "openai_api_compatible",
                ):
                    try:
                        svc._get_provider_configuration(TENANT_ID, provider)
                        print(f"provider ready: {provider}")
                        return configure_models(svc, provider)
                    except Exception:
                        continue
                print(f"wait providers... {i}")
            except Exception as exc:
                print("wait error", exc)

        print("provider still not ready", file=sys.stderr)
        return 1


def configure_models(svc, provider: str) -> int:
    print(f"==> configure with provider {provider}")
    if "openai_api_compatible" in provider:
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
                    "display_name": f"SF {LLM}",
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
                    "display_name": f"SF {EMBED}",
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
                    "display_name": f"SF {RERANK}",
                },
            ),
        ]
        for mt, mn, creds in models:
            print("add", mt, mn)
            try:
                svc.create_model_credential(
                    tenant_id=TENANT_ID,
                    provider=provider,
                    model_type=mt,
                    model=mn,
                    credentials=creds,
                    credential_name=f"sf-{mt}",
                )
                print("  created")
            except Exception as exc:
                print("  create", exc)
                traceback.print_exc()
            try:
                svc.update_default_model_of_model_type(
                    tenant_id=TENANT_ID, model_type=mt, provider=provider, model=mn
                )
                print("  default ok")
            except Exception as exc:
                print("  default", exc)
    else:
        # native siliconflow: provider-level api_key
        try:
            svc.create_provider_credential(
                tenant_id=TENANT_ID,
                provider=provider,
                credentials={"api_key": API_KEY, "use_international_endpoint": "false"},
                credential_name="siliconflow-edumind",
            )
            print("provider credential ok")
        except Exception as exc:
            print("provider credential", exc)
            traceback.print_exc()
        for mt, mn in (("llm", LLM), ("text-embedding", EMBED), ("rerank", RERANK)):
            try:
                svc.update_default_model_of_model_type(
                    tenant_id=TENANT_ID, model_type=mt, provider=provider, model=mn
                )
                print("default", mt, mn, "ok")
            except Exception as exc:
                print("default fail", mt, exc)
                traceback.print_exc()
    print("DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
