#!/usr/bin/env python3
"""
Import knowledge/chinese/**/*.md into a Dify knowledge base via Dataset API.

Required:
  set DIFY_DATASET_API_KEY=dataset-xxxx

Usage:
  python scripts/import-chinese-kb.py
  python scripts/import-chinese-kb.py --reuse
  python scripts/import-chinese-kb.py --limit 5 --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO_ROOT / "knowledge" / "chinese"
DEFAULT_STATE = REPO_ROOT / ".cache" / "chinese-kb-import-state.json"
DEFAULT_BASE = os.environ.get("DIFY_API_BASE", "http://localhost/v1")
DEFAULT_NAME = "EduMind-语文古诗"
DEFAULT_DESC = (
    "唐诗三百首、宋词三百首、蒙学三字经（chinese-poetry，MIT）"
)


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


class DifyClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 120.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                if not raw:
                    return None
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} {method} {path}: {err_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Request failed {method} {path}: {exc}") from exc


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"dataset_id": None, "dataset_name": None, "documents": {}, "failed": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def list_markdown_files(source: Path) -> list[Path]:
    files = sorted(source.rglob("*.md"))
    return [p for p in files if p.is_file()]


def doc_name_for(path: Path, source: Path) -> str:
    rel = path.relative_to(source).as_posix()
    # Dataset document names: keep path so duplicates across folders are unique
    return rel


def find_dataset_by_name(client: DifyClient, name: str) -> dict[str, Any] | None:
    page = 1
    while True:
        data = client.request("GET", "/datasets", query={"page": page, "limit": 100})
        items = data.get("data") or []
        for item in items:
            if item.get("name") == name:
                return item
        if not data.get("has_more"):
            break
        page += 1
    return None


def create_dataset(
    client: DifyClient,
    name: str,
    description: str,
    *,
    indexing_technique: str = "high_quality",
) -> dict[str, Any]:
    # high_quality needs a default text-embedding model; economy works without it.
    search_method = "hybrid_search" if indexing_technique == "high_quality" else "keyword_search"
    payload: dict[str, Any] = {
        "name": name,
        "description": description,
        "indexing_technique": indexing_technique,
        "permission": "only_me",
        "provider": "vendor",
        "retrieval_model": {
            "search_method": search_method,
            "reranking_enable": False,
            "top_k": 5,
            "score_threshold_enabled": False,
        },
    }
    return client.request("POST", "/datasets", body=payload)


def create_document_by_text(
    client: DifyClient,
    dataset_id: str,
    name: str,
    text: str,
    *,
    indexing_technique: str = "high_quality",
) -> dict[str, Any]:
    # This Dify version requires indexing_technique on every document create
    # (not only the first doc).
    payload: dict[str, Any] = {
        "name": name,
        "text": text,
        "indexing_technique": indexing_technique,
        "doc_form": "text_model",
        "doc_language": "Chinese",
        "process_rule": {"mode": "automatic"},
    }
    # Prefer hyphenated route; fall back to underscore alias
    try:
        return client.request(
            "POST",
            f"/datasets/{dataset_id}/document/create-by-text",
            body=payload,
        )
    except RuntimeError as exc:
        if "404" not in str(exc):
            raise
        return client.request(
            "POST",
            f"/datasets/{dataset_id}/document/create_by_text",
            body=payload,
        )


def upload_with_retry(
    client: DifyClient,
    dataset_id: str,
    name: str,
    text: str,
    *,
    indexing_technique: str = "high_quality",
    retries: int = 3,
) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return create_document_by_text(
                client,
                dataset_id,
                name,
                text,
                indexing_technique=indexing_technique,
            )
        except RuntimeError as exc:
            last_err = exc
            msg = str(exc)
            # Don't retry hard client errors except rate limit / server
            if any(x in msg for x in ("HTTP 401", "HTTP 403", "HTTP 400", "HTTP 409")):
                # 400 may be transient provider issues — retry those
                if "HTTP 400" in msg and "provider" in msg.lower():
                    pass
                elif "HTTP 400" not in msg:
                    raise
                else:
                    # permanent invalid_param — fail fast
                    if "invalid_param" in msg and "provider" not in msg.lower():
                        raise
            wait = min(2 ** attempt, 20)
            eprint(f"  retry {attempt}/{retries} after error, sleep {wait}s: {msg[:200]}")
            time.sleep(wait)
    assert last_err is not None
    raise last_err


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Chinese poetry KB into Dify")
    parser.add_argument("--base-url", default=DEFAULT_BASE)
    parser.add_argument("--name", default=DEFAULT_NAME)
    parser.add_argument("--description", default=DEFAULT_DESC)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--reuse", action="store_true", help="Reuse existing dataset with same name")
    parser.add_argument(
        "--indexing",
        default=os.environ.get("DIFY_INDEXING_TECHNIQUE", "high_quality"),
        choices=("high_quality", "economy"),
        help="high_quality needs embedding model; economy works without",
    )
    parser.add_argument("--limit", type=int, default=0, help="Only import first N files (0=all)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sleep", type=float, default=0.15, help="Delay between uploads (seconds)")
    args = parser.parse_args()

    api_key = os.environ.get("DIFY_DATASET_API_KEY", "").strip()
    if not api_key and not args.dry_run:
        eprint(
            "Missing DIFY_DATASET_API_KEY.\n"
            "  PowerShell: $env:DIFY_DATASET_API_KEY = 'dataset-xxxx'\n"
            "  Create key in Dify console → Knowledge → API"
        )
        return 2

    source: Path = args.source
    if not source.is_dir():
        eprint(f"Source not found: {source}")
        return 2

    files = list_markdown_files(source)
    if args.limit and args.limit > 0:
        files = files[: args.limit]

    print(f"Source: {source}")
    print(f"Files:  {len(files)}")
    print(f"API:    {args.base_url}")
    print(f"Name:   {args.name}")

    if args.dry_run:
        for p in files[:20]:
            print(f"  would upload: {doc_name_for(p, source)}")
        if len(files) > 20:
            print(f"  ... and {len(files) - 20} more")
        return 0

    client = DifyClient(args.base_url, api_key)
    state = load_state(args.state)

    dataset_id = state.get("dataset_id")
    if dataset_id and state.get("dataset_name") == args.name:
        print(f"Using dataset from state: {dataset_id}")
    else:
        existing = find_dataset_by_name(client, args.name)
        if existing:
            if not args.reuse and not state.get("dataset_id"):
                eprint(
                    f"Dataset '{args.name}' already exists (id={existing.get('id')}). "
                    "Re-run with --reuse to continue importing into it."
                )
                return 3
            dataset_id = existing["id"]
            print(f"Reusing existing dataset: {dataset_id}")
        else:
            print("Creating dataset...")
            try:
                created = create_dataset(
                    client,
                    args.name,
                    args.description,
                    indexing_technique=args.indexing,
                )
            except RuntimeError as exc:
                if "text-embedding" in str(exc) and args.indexing == "high_quality":
                    eprint(
                        "No default embedding model; falling back to indexing=economy. "
                        "Configure embedding in Dify console for hybrid/vector search."
                    )
                    args.indexing = "economy"
                    created = create_dataset(
                        client,
                        args.name,
                        args.description,
                        indexing_technique="economy",
                    )
                else:
                    raise
            dataset_id = created.get("id")
            if not dataset_id:
                eprint(f"Unexpected create response: {created}")
                return 1
            print(f"Created dataset: {dataset_id} (indexing={args.indexing})")
        state["dataset_id"] = dataset_id
        state["dataset_name"] = args.name
        state["indexing_technique"] = args.indexing
        save_state(args.state, state)

    indexing = state.get("indexing_technique") or args.indexing
    docs_done: dict[str, Any] = state.setdefault("documents", {})
    failed: dict[str, str] = state.setdefault("failed", {})

    success = 0
    skip = 0
    fail_n = 0

    for idx, path in enumerate(files, start=1):
        name = doc_name_for(path, source)
        if name in docs_done:
            skip += 1
            continue
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            eprint(f"[{idx}/{len(files)}] skip empty: {name}")
            skip += 1
            continue
        try:
            resp = upload_with_retry(
                client,
                dataset_id,
                name,
                text,
                indexing_technique=indexing,
            )
            document = resp.get("document") if isinstance(resp, dict) else None
            doc_id = (document or {}).get("id") if isinstance(document, dict) else resp.get("id")
            batch = resp.get("batch") if isinstance(resp, dict) else None
            try:
                rel_path = str(path.resolve().relative_to(REPO_ROOT)).replace("\\", "/")
            except ValueError:
                rel_path = name
            docs_done[name] = {
                "document_id": doc_id,
                "batch": batch,
                "path": rel_path,
            }
            failed.pop(name, None)
            success += 1
            if success % 25 == 0 or success == 1:
                print(f"[{idx}/{len(files)}] ok={success} skip={skip} fail={fail_n} last={name}")
                save_state(args.state, state)
            time.sleep(args.sleep)
        except Exception as exc:  # noqa: BLE001
            fail_n += 1
            failed[name] = str(exc)[:500]
            eprint(f"[{idx}/{len(files)}] FAIL {name}: {exc}")
            save_state(args.state, state)
            # Abort on auth errors
            if "HTTP 401" in str(exc) or "HTTP 403" in str(exc):
                eprint("Auth failed; stop.")
                return 1

    save_state(args.state, state)
    print("")
    print("=== Done ===")
    print(f"dataset_id: {dataset_id}")
    print(f"uploaded this run: {success}")
    print(f"skipped (already): {skip}")
    print(f"failed: {fail_n}")
    print(f"total in state: {len(docs_done)}")
    print(f"state file: {args.state}")
    print("")
    print("在 Dify 控制台打开知识库，确认索引完成后做召回测试：")
    print("  - 静夜思 / 靜夜思")
    print("  - 人之初")
    print("  - 驿外断桥边")
    if fail_n:
        print(f"\n有失败项，可修问题后重新运行（会跳过已成功文档）。")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
