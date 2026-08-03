from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

class KnowledgeStore:
    """Load prebuilt topics index and serve markdown bodies from knowledge/."""

    def __init__(self, knowledge_root: Path) -> None:
        self.root = knowledge_root
        self.index_path = knowledge_root / "_index" / "topics.json"
        self._data: dict[str, Any] | None = None
        self._by_id: dict[str, dict[str, Any]] = {}

    def reload(self) -> None:
        if not self.index_path.is_file():
            self._data = {
                "version": "0",
                "topic_count": 0,
                "practice_count": 0,
                "topics": [],
                "practices": [],
            }
            self._by_id = {}
            return
        raw = self.index_path.read_text(encoding="utf-8")
        self._data = json.loads(raw)
        self._by_id = {t["id"]: t for t in self._data.get("topics", []) if "id" in t}

    @property
    def data(self) -> dict[str, Any]:
        if self._data is None:
            self.reload()
        assert self._data is not None
        return self._data

    def list_topics(
        self,
        *,
        subject: str | None = None,
        stage: str | None = None,
        topic_type: str | None = None,
        chapter: str | None = None,
        q: str | None = None,
    ) -> list[dict[str, Any]]:
        items = list(self.data.get("topics", []))
        if subject:
            items = [t for t in items if t.get("subject") == subject]
        if stage:
            items = [
                t
                for t in items
                if stage in t.get("stages", []) or t.get("stage") == stage or t.get("stage") == "all"
            ]
        if topic_type:
            items = [t for t in items if t.get("type") == topic_type]
        if chapter:
            items = [t for t in items if t.get("chapter") == chapter]
        if q:
            ql = q.strip().lower()
            items = [
                t
                for t in items
                if ql in (t.get("title") or "").lower()
                or ql in (t.get("chapter") or "").lower()
                or ql in (t.get("author") or "").lower()
            ]
        return items

    def get_topic(self, topic_id: str) -> dict[str, Any] | None:
        if self._data is None:
            self.reload()
        return self._by_id.get(topic_id)

    def get_topic_detail(self, topic_id: str) -> dict[str, Any] | None:
        meta = self.get_topic(topic_id)
        if not meta:
            return None
        rel = meta.get("path", "")
        path = (self.root / rel).resolve()
        try:
            path.relative_to(self.root.resolve())
        except ValueError:
            return None
        if not path.is_file():
            return {**meta, "content": "", "error": "file_missing"}
        content = path.read_text(encoding="utf-8")
        # strip YAML front matter for reading UX
        if content.startswith("---"):
            end = content.find("\n---", 3)
            if end != -1:
                content = content[end + 4 :].lstrip("\n")
        return {**meta, "content": content}

    def list_practices(
        self,
        *,
        subject: str | None = None,
        stage: str | None = None,
        topic_id: str | None = None,
    ) -> list[dict[str, Any]]:
        practices = list(self.data.get("practices", []))
        if topic_id:
            return [p for p in practices if p.get("topic_id") == topic_id]

        # filter via topic metadata
        topic_ids = {
            t["id"]
            for t in self.list_topics(subject=subject, stage=stage)
        }
        return [p for p in practices if p.get("topic_id") in topic_ids]

    def chapters(self, subject: str | None = None, stage: str | None = None) -> list[dict[str, Any]]:
        counts: dict[str, int] = {}
        for t in self.list_topics(subject=subject, stage=stage):
            ch = t.get("chapter") or "未分类"
            counts[ch] = counts.get(ch, 0) + 1
        return [{"name": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: x[0])]


@lru_cache
def get_knowledge_store() -> KnowledgeStore:
    from app.config import get_settings

    settings = get_settings()
    root = Path(settings.knowledge_root)
    if not root.is_absolute():
        # Prefer repo-relative knowledge/ when running locally (gateway/ as cwd)
        candidates = [
            root,
            Path.cwd() / root,
            Path.cwd().parent / "knowledge",
            Path(__file__).resolve().parents[2] / "knowledge",
        ]
        for c in candidates:
            if (c / "_index" / "topics.json").is_file() or c.is_dir():
                root = c.resolve()
                break
    store = KnowledgeStore(root)
    store.reload()
    return store
