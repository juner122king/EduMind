#!/usr/bin/env python3
"""Build knowledge/_index/topics.json from knowledge/**/*.md for the Android catalog API.

Usage (repo root):
  python scripts/build-knowledge-index.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "knowledge"
OUT_DIR = KNOWLEDGE / "_index"
OUT_FILE = OUT_DIR / "topics.json"

SKIP_NAMES = {"00-index.md", "README.md"}
SKIP_DIR_PARTS = {"_templates", "_index"}

STAGE_MAP = {
    "小学": "primary",
    "初中": "junior",
    "高中": "senior",
    "primary": "primary",
    "junior": "junior",
    "senior": "senior",
    "全学段": "all",
}

SUBJECT_DIR_MAP = {
    "math": "math",
    "chinese": "chinese",
    "english": "english",
    "physics": "physics",
    "chemistry": "chemistry",
    "biology": "biology",
    "history": "history",
    "geography": "geography",
    "politics": "politics",
}

SUBJECT_NAME_CN = {
    "数学": "math",
    "语文": "chinese",
    "英语": "english",
    "物理": "physics",
    "化学": "chemistry",
    "生物": "biology",
    "历史": "history",
    "地理": "geography",
    "政治": "politics",
}

FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
TITLE_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
QUESTION_RE = re.compile(
    r"\*\*题干\*\*[：:]\s*(.+?)(?=\n\n|\n\*\*|\n## |\Z)",
    re.DOTALL,
)
ANSWER_RE = re.compile(
    r"\*\*结论\*\*[：:]\s*(.+?)(?=\n\n|\n\*\*|\n## |\Z)",
    re.DOTALL,
)


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    m = FRONT_MATTER_RE.match(text)
    if not m:
        return {}, text
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, val = line.partition(":")
        meta[key.strip()] = val.strip()
    body = text[m.end() :]
    return meta, body


def slug_id(subject: str, rel_path: str) -> str:
    """Stable short id from subject + relative path."""
    digest = hashlib.sha1(f"{subject}:{rel_path}".encode("utf-8")).hexdigest()[:12]
    stem = Path(rel_path).stem
    # keep readable prefix (ascii-safe length bound)
    safe = re.sub(r"[^\w\u4e00-\u9fff\-]+", "-", stem)[:40].strip("-")
    return f"{subject}-{safe}-{digest}" if safe else f"{subject}-{digest}"


def infer_type(filename: str, chapter: str) -> str:
    name = filename
    if name.startswith("例题") or "例题" in name:
        return "example"
    if name.startswith("考点") or "考点" in name:
        return "exam"
    if chapter and ("例题" in chapter or "例题解析" in chapter):
        return "example"
    return "knowledge"


def stages_for(meta: dict[str, str], rel_parts: list[str], subject: str) -> list[str]:
    raw = meta.get("学段", "").strip()
    if raw:
        code = STAGE_MAP.get(raw)
        if code == "all":
            return ["primary", "junior", "senior"]
        if code:
            return [code]

    # path-based for math
    for part in rel_parts:
        if part in ("primary", "junior", "senior"):
            return [part]

    # chinese defaults by collection
    if subject == "chinese":
        joined = "/".join(rel_parts)
        if "mengxue" in joined or "sanzijing" in joined:
            return ["primary", "junior"]
        # poetry useful across stages
        return ["primary", "junior", "senior"]

    return ["primary", "junior", "senior"]


def chapter_for(meta: dict[str, str], rel_parts: list[str], subject: str) -> str:
    if meta.get("章节"):
        return meta["章节"]
    if meta.get("类别"):
        return meta["类别"]
    if meta.get("书名"):
        return meta["书名"]
    # path folders under subject
    if len(rel_parts) >= 2:
        folder = rel_parts[-2]
        folder_labels = {
            "primary": "小学",
            "junior": "初中",
            "senior": "高中",
            "tang300": "唐诗三百首",
            "song300": "宋词三百首",
            "sanzijing": "三字经",
            "poetry": "古诗文",
            "mengxue": "蒙学",
        }
        return folder_labels.get(folder, folder)
    return "未分类"


def extract_practice(body: str, topic_id: str, title: str) -> list[dict]:
    questions = QUESTION_RE.findall(body)
    answers = ANSWER_RE.findall(body)
    items: list[dict] = []
    for i, q in enumerate(questions):
        ans = answers[i].strip() if i < len(answers) else ""
        q_clean = re.sub(r"\s+", " ", q.strip())
        a_clean = re.sub(r"\s+", " ", ans)
        if not q_clean:
            continue
        items.append(
            {
                "id": f"{topic_id}-q{i + 1}",
                "topic_id": topic_id,
                "prompt": q_clean,
                "answer": a_clean,
                "type": "short_answer",
            }
        )
    # exam / knowledge without explicit 题干: self-check card
    if not items and ("考点" in title or "清单" in title):
        items.append(
            {
                "id": f"{topic_id}-q1",
                "topic_id": topic_id,
                "prompt": f"请用自己的话复述「{title}」的核心要点，并对照正文自检。",
                "answer": "请对照知识点正文中的小结与易错点进行自评。",
                "type": "self_check",
            }
        )
    return items


def collect_topics() -> dict:
    topics: list[dict] = []
    practices: list[dict] = []

    for subject_dir in sorted(KNOWLEDGE.iterdir()):
        if not subject_dir.is_dir():
            continue
        if subject_dir.name.startswith("_") or subject_dir.name in SKIP_DIR_PARTS:
            continue
        subject = SUBJECT_DIR_MAP.get(subject_dir.name, subject_dir.name)
        for path in sorted(subject_dir.rglob("*.md")):
            if any(p in SKIP_DIR_PARTS for p in path.parts):
                continue
            if path.name in SKIP_NAMES:
                continue
            rel = path.relative_to(KNOWLEDGE).as_posix()
            rel_under_subject = path.relative_to(subject_dir).as_posix()
            text = path.read_text(encoding="utf-8")
            meta, body = parse_front_matter(text)

            # subject override from front matter
            subj_meta = meta.get("学科", "")
            if subj_meta in SUBJECT_NAME_CN:
                subject_id = SUBJECT_NAME_CN[subj_meta]
            else:
                subject_id = subject

            title_m = TITLE_RE.search(body)
            title = (title_m.group(1).strip() if title_m else path.stem).strip()
            stages = stages_for(meta, path.relative_to(subject_dir).parts, subject_id)
            chapter = chapter_for(meta, list(path.relative_to(subject_dir).parts), subject_id)
            ttype = infer_type(path.stem, chapter)
            tid = slug_id(subject_id, rel_under_subject)

            grade = meta.get("年级", "")
            author = meta.get("作者", "")
            category = meta.get("类别", "")

            topic = {
                "id": tid,
                "title": title,
                "subject": subject_id,
                "stages": stages,
                "stage": stages[0] if stages else "primary",
                "grade": grade,
                "chapter": chapter,
                "type": ttype,
                "path": rel,
                "author": author,
                "category": category,
            }
            topics.append(topic)

            if ttype in ("example", "exam"):
                practices.extend(extract_practice(body, tid, title))

    topics.sort(key=lambda t: (t["subject"], t["stage"], t["chapter"], t["title"]))
    return {
        "version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "topic_count": len(topics),
        "practice_count": len(practices),
        "topics": topics,
        "practices": practices,
    }


def main() -> int:
    if not KNOWLEDGE.is_dir():
        print(f"knowledge dir not found: {KNOWLEDGE}", file=sys.stderr)
        return 1
    data = collect_topics()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {OUT_FILE.relative_to(ROOT)} "
        f"({data['topic_count']} topics, {data['practice_count']} practices)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
