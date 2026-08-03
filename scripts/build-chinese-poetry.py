#!/usr/bin/env python3
"""
Build EduMind Chinese poetry / mengxue Markdown from chinese-poetry JSON.

Default corpora (MIT, https://github.com/chinese-poetry/chinese-poetry):
  - 唐诗三百首  蒙学/tangshisanbaishou.json
  - 宋词三百首  宋词/宋词三百首.json
  - 三字经(新版) 蒙学/sanzijing-new.json

Usage:
  python scripts/build-chinese-poetry.py
  python scripts/build-chinese-poetry.py --only tang300,sanzijing
  python scripts/build-chinese-poetry.py --simplified
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO_ROOT / "knowledge" / "chinese"
DEFAULT_CACHE = REPO_ROOT / ".cache" / "chinese-poetry"
VERSION = "demo-2026.08"
SOURCE_REPO = "https://github.com/chinese-poetry/chinese-poetry"
RAW_BASE = (
    "https://raw.githubusercontent.com/chinese-poetry/chinese-poetry/master"
)

# url path relative to raw base → (corpus_id, cache_filename)
CORPORA: dict[str, dict[str, str]] = {
    "tang300": {
        "url_path": "蒙学/tangshisanbaishou.json",
        "cache": "tangshisanbaishou.json",
        "label": "唐诗三百首",
        "out_rel": "poetry/tang300",
    },
    "song300": {
        "url_path": "宋词/宋词三百首.json",
        "cache": "songci300.json",
        "label": "宋词三百首",
        "out_rel": "poetry/song300",
    },
    "sanzijing": {
        "url_path": "蒙学/sanzijing-new.json",
        "cache": "sanzijing-new.json",
        "label": "三字经（新版）",
        "out_rel": "mengxue/sanzijing",
    },
}

INVALID_FS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WS = re.compile(r"\s+")


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def sanitize_filename(name: str, max_len: int = 80) -> str:
    name = WS.sub("", name.strip())
    name = INVALID_FS.sub("·", name)
    name = name.replace("…", "").strip(" .")
    if not name:
        name = "untitled"
    if len(name) > max_len:
        name = name[:max_len].rstrip(" .·")
    return name


def first_chars(text: str, n: int = 8) -> str:
    text = WS.sub("", text)
    text = re.sub(r"[，。？！、；：,.!?;:\"'（）()【】\[\]《》〈〉·—…\s]+", "", text)
    return text[:n] if text else "句"


def maybe_simplify(text: str, enabled: bool, converter: Any | None) -> str:
    if not enabled or converter is None or not text:
        return text
    return converter.convert(text)


def load_converter(enabled: bool) -> Any | None:
    if not enabled:
        return None
    try:
        from opencc import OpenCC  # type: ignore

        return OpenCC("t2s")
    except Exception as exc:  # noqa: BLE001
        eprint(
            f"[warn] --simplified requested but OpenCC unavailable ({exc}). "
            "Install: pip install opencc-python-reimplemented"
        )
        return None


def download_json(url_path: str, cache_file: Path, force: bool) -> Any:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    if cache_file.exists() and not force:
        print(f"  cache hit: {cache_file.name}")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    # Encode non-ASCII path segments for HTTP request line
    encoded_path = "/".join(
        urllib.parse.quote(seg, safe="") for seg in url_path.split("/")
    )
    url = f"{RAW_BASE}/{encoded_path}"
    print(f"  downloading: {url_path}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "EduMind-build-chinese-poetry/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read()
    except urllib.error.URLError as exc:
        raise SystemExit(f"Failed to download {url}: {exc}") from exc

    cache_file.write_bytes(raw)
    return json.loads(raw.decode("utf-8"))


def write_md(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body.rstrip() + "\n", encoding="utf-8")


def unique_path(dir_path: Path, stem: str, used: set[str]) -> Path:
    base = sanitize_filename(stem)
    name = base
    i = 2
    while name.lower() in used:
        name = f"{base}-{i}"
        i += 1
    used.add(name.lower())
    return dir_path / f"{name}.md"


def join_paragraphs(paragraphs: Iterable[str]) -> str:
    lines = [p.strip() for p in paragraphs if p and str(p).strip()]
    return "\n".join(lines)


def render_poem_md(
    *,
    category: str,
    genre: str,
    author: str,
    title: str,
    paragraphs: list[str],
    source_label: str,
    keywords: list[str],
) -> str:
    body = join_paragraphs(paragraphs)
    kw = " ".join(k for k in keywords if k)
    return f"""---
学科: 语文
类别: {category}
体裁: {genre}
作者: {author}
篇名: {title}
来源: chinese-poetry / {source_label}
版本: {VERSION}
适用对象: 学员, 教师
---

# {title}

**作者**：{author}  
**体裁**：{genre}  

## 原文

{body}

## 检索关键词

{kw}
"""


def render_sanzijing_segment_md(
    *,
    author: str,
    index: int,
    text: str,
    source_label: str,
) -> str:
    head = first_chars(text, 12)
    return f"""---
学科: 语文
类别: 蒙学
书名: 三字经
作者: {author}
段落序号: {index}
来源: chinese-poetry / {source_label}
版本: {VERSION}
适用对象: 学员, 教师
---

# 三字经 · 第 {index} 段

## 原文

{text}

## 检索关键词

三字经 {head}
"""


def render_sanzijing_overview_md(
    *,
    author: str,
    tags: str,
    paragraphs: list[str],
    source_label: str,
) -> str:
    total = len(paragraphs)
    preview_n = min(8, total)
    previews = "\n".join(
        f"{i + 1}. {paragraphs[i]}" for i in range(preview_n)
    )
    tail = "\n".join(
        f"{i + 1}. {paragraphs[i]}"
        for i in range(max(0, total - 3), total)
    )
    return f"""---
学科: 语文
类别: 蒙学
书名: 三字经
作者: {author}
版本标签: {tags or "新版"}
段落总数: {total}
来源: chinese-poetry / {source_label}
版本: {VERSION}
适用对象: 学员, 教师
---

# 三字经 · 总览

**作者**（传统题署）：{author}  
**版本**：{tags or "新版"}（上游 `sanzijing-new.json`）  
**句组段数**：{total}  

本目录按 **一句组一段** 拆分为独立 Markdown，便于检索接句与默写。  
全文不在此重复；请按段落序号打开同目录 `001-…` 等文件。

## 开篇名句（前 {preview_n} 段）

{previews}

## 收束名句（末段）

{tail}

## 检索关键词

三字经 蒙学 王应麟 人之初 性本善
"""


def clear_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def convert_tang300(
    data: Any,
    out_dir: Path,
    simplify: bool,
    converter: Any | None,
) -> dict[str, Any]:
    clear_dir(out_dir)
    used: set[str] = set()
    authors: Counter[str] = Counter()
    genres: Counter[str] = Counter()
    count = 0

    content = data.get("content") if isinstance(data, dict) else None
    if not isinstance(content, list):
        raise SystemExit("Unexpected 唐诗三百首 schema: missing content[]")

    for block in content:
        if not isinstance(block, dict):
            continue
        genre = maybe_simplify(str(block.get("type") or "唐诗"), simplify, converter)
        poems = block.get("content") or []
        if not isinstance(poems, list):
            continue
        for poem in poems:
            if not isinstance(poem, dict):
                continue
            author = maybe_simplify(str(poem.get("author") or "佚名"), simplify, converter)
            title = maybe_simplify(
                str(poem.get("chapter") or poem.get("subchapter") or "无题"),
                simplify,
                converter,
            )
            sub = poem.get("subchapter")
            if sub and str(sub).strip() and str(sub).strip() != str(poem.get("chapter") or "").strip():
                title = maybe_simplify(
                    f"{poem.get('chapter')}（{sub}）",
                    simplify,
                    converter,
                )
            paras_raw = poem.get("paragraphs") or []
            paragraphs = [
                maybe_simplify(str(p), simplify, converter) for p in paras_raw
            ]
            if not any(paragraphs):
                continue
            stem = f"{author}-{title}"
            path = unique_path(out_dir, stem, used)
            md = render_poem_md(
                category="唐诗",
                genre=genre,
                author=author,
                title=title,
                paragraphs=paragraphs,
                source_label="唐诗三百首",
                keywords=[author, title, genre],
            )
            write_md(path, md)
            authors[author] += 1
            genres[genre] += 1
            count += 1

    return {"count": count, "authors": authors, "genres": genres}


def convert_song300(
    data: Any,
    out_dir: Path,
    simplify: bool,
    converter: Any | None,
) -> dict[str, Any]:
    clear_dir(out_dir)
    used: set[str] = set()
    authors: Counter[str] = Counter()
    genres: Counter[str] = Counter()
    count = 0

    if not isinstance(data, list):
        raise SystemExit("Unexpected 宋词三百首 schema: expected JSON array")

    for item in data:
        if not isinstance(item, dict):
            continue
        author = maybe_simplify(str(item.get("author") or "佚名"), simplify, converter)
        rhythmic = maybe_simplify(str(item.get("rhythmic") or "词"), simplify, converter)
        paras_raw = item.get("paragraphs") or []
        paragraphs = [
            maybe_simplify(str(p), simplify, converter) for p in paras_raw
        ]
        if not any(paragraphs):
            continue
        # 词常无独立篇名：用词牌 + 首句前几字
        first = first_chars(paragraphs[0], 6)
        title = f"{rhythmic}·{first}"
        stem = f"{author}-{rhythmic}-{first}"
        path = unique_path(out_dir, stem, used)
        md = render_poem_md(
            category="宋词",
            genre=rhythmic,
            author=author,
            title=title,
            paragraphs=paragraphs,
            source_label="宋词三百首",
            keywords=[author, rhythmic, first, "宋词"],
        )
        write_md(path, md)
        authors[author] += 1
        genres[rhythmic] += 1
        count += 1

    return {"count": count, "authors": authors, "genres": genres}


def convert_sanzijing(
    data: Any,
    out_dir: Path,
    simplify: bool,
    converter: Any | None,
) -> dict[str, Any]:
    clear_dir(out_dir)
    if not isinstance(data, dict):
        raise SystemExit("Unexpected 三字经 schema: expected object")

    author = maybe_simplify(str(data.get("author") or "王应麟"), simplify, converter)
    tags = maybe_simplify(str(data.get("tags") or "新版"), simplify, converter)
    paragraphs_raw = data.get("paragraphs") or []
    if not isinstance(paragraphs_raw, list) or not paragraphs_raw:
        raise SystemExit("Unexpected 三字经 schema: missing paragraphs[]")

    paragraphs = [
        maybe_simplify(str(p).strip(), simplify, converter)
        for p in paragraphs_raw
        if str(p).strip()
    ]

    source_label = "蒙学/sanzijing-new"
    overview = render_sanzijing_overview_md(
        author=author,
        tags=tags,
        paragraphs=paragraphs,
        source_label=source_label,
    )
    write_md(out_dir / "00-总览.md", overview)

    for i, text in enumerate(paragraphs, start=1):
        head = first_chars(text, 8)
        fname = f"{i:03d}-{sanitize_filename(head)}.md"
        md = render_sanzijing_segment_md(
            author=author,
            index=i,
            text=text,
            source_label=source_label,
        )
        write_md(out_dir / fname, md)

    return {
        "count": len(paragraphs),
        "authors": Counter({author: 1}),
        "genres": Counter({"三字经句组": len(paragraphs)}),
        "tags": tags,
    }


def write_index(
    out_root: Path,
    stats: dict[str, dict[str, Any]],
    simplified: bool,
) -> None:
    lines: list[str] = [
        "---",
        "学科: 语文",
        f"版本: {VERSION}",
        "来源: chinese-poetry (MIT)",
        "---",
        "",
        "# EduMind 语文古诗 / 蒙学知识库索引",
        "",
        f"数据来源：[{SOURCE_REPO}]({SOURCE_REPO})（MIT）。",
        "本目录为 RAG 友好 Markdown 转换产物，**仅含原文与结构化元数据**，不含自动生成的赏析。",
        "",
        f"- 文本形态：{'简体（OpenCC t2s）' if simplified else '上游原样（多为繁体）'}",
        f"- 构建版本：`{VERSION}`",
        "",
        "## 收录范围",
        "",
        "| 子集 | 目录 | 条数 | 说明 |",
        "|------|------|------|------|",
    ]

    labels = {
        "tang300": ("唐诗三百首", "poetry/tang300/"),
        "song300": ("宋词三百首", "poetry/song300/"),
        "sanzijing": ("三字经（新版）", "mengxue/sanzijing/"),
    }
    for key, (label, rel) in labels.items():
        if key not in stats:
            lines.append(f"| {label} | `{rel}` | — | 本次未生成 |")
            continue
        n = stats[key]["count"]
        extra = "一句组一文件 + 总览" if key == "sanzijing" else "一首一文件"
        lines.append(f"| {label} | `{rel}` | {n} | {extra} |")

    lines.extend(
        [
            "",
            "## 导入 Dify",
            "",
            "1. 新建知识库 **EduMind-语文古诗**",
            "2. 上传本目录全部 `.md`（含 `poetry/` 与 `mengxue/`）",
            "3. 建议：混合检索 + Rerank；按标题分段",
            "4. 应用提示词见 `prompts/system-chinese-poetry.md`",
            "",
            "## 作者作品量（Top 10）",
            "",
        ]
    )

    all_authors: Counter[str] = Counter()
    for key, s in stats.items():
        if key == "sanzijing":
            continue
        all_authors.update(s.get("authors") or {})
    if all_authors:
        for name, n in all_authors.most_common(10):
            lines.append(f"- {name}：{n}")
    else:
        lines.append("- （无诗/词统计）")

    if "sanzijing" in stats:
        s = stats["sanzijing"]
        lines.extend(
            [
                "",
                "## 三字经",
                "",
                f"- 段数：{s['count']}",
                f"- 题署作者：{next(iter(s['authors'].keys()), '王应麟')}",
                f"- 版本标签：{s.get('tags', '新版')}",
            ]
        )

    lines.extend(
        [
            "",
            "## 重新生成",
            "",
            "```bash",
            "python scripts/build-chinese-poetry.py",
            "```",
            "",
            "可选：`python scripts/build-chinese-poetry.py --simplified`",
            "",
        ]
    )
    write_md(out_root / "00-index.md", "\n".join(lines))


def parse_only(value: str | None) -> set[str]:
    if not value:
        return set(CORPORA.keys())
    keys = {x.strip() for x in value.split(",") if x.strip()}
    unknown = keys - set(CORPORA.keys())
    if unknown:
        raise SystemExit(
            f"Unknown --only keys: {sorted(unknown)}; "
            f"allowed: {', '.join(CORPORA)}"
        )
    return keys


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Chinese poetry MD for EduMind")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Output root (default: {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE,
        help=f"JSON cache dir (default: {DEFAULT_CACHE})",
    )
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help="Comma-separated corpora: tang300,song300,sanzijing",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download JSON even if cache exists",
    )
    parser.add_argument(
        "--simplified",
        action="store_true",
        help="Convert traditional→simplified via OpenCC if installed",
    )
    args = parser.parse_args()

    selected = parse_only(args.only)
    converter = load_converter(args.simplified)
    simplify = bool(args.simplified and converter is not None)
    if args.simplified and not simplify:
        eprint("[warn] continuing without simplified conversion")

    out_root: Path = args.out
    out_root.mkdir(parents=True, exist_ok=True)
    stats: dict[str, dict[str, Any]] = {}

    print(f"Output: {out_root}")
    print(f"Selected: {', '.join(sorted(selected))}")

    for key in ("tang300", "song300", "sanzijing"):
        if key not in selected:
            continue
        meta = CORPORA[key]
        print(f"\n== {meta['label']} ==")
        data = download_json(
            meta["url_path"],
            args.cache_dir / meta["cache"],
            force=args.force_download,
        )
        out_dir = out_root / meta["out_rel"]
        if key == "tang300":
            stats[key] = convert_tang300(data, out_dir, simplify, converter)
        elif key == "song300":
            stats[key] = convert_song300(data, out_dir, simplify, converter)
        else:
            stats[key] = convert_sanzijing(data, out_dir, simplify, converter)
        print(f"  wrote {stats[key]['count']} items → {out_dir}")

    write_index(out_root, stats, simplified=simplify)
    print(f"\nIndex: {out_root / '00-index.md'}")
    print("Done.")


if __name__ == "__main__":
    main()
