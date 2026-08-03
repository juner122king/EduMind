---
学科: 语文
版本: demo-2026.08
来源: chinese-poetry (MIT)
---

# EduMind 语文古诗 / 蒙学知识库索引

数据来源：[https://github.com/chinese-poetry/chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（MIT）。
本目录为 RAG 友好 Markdown 转换产物，**仅含原文与结构化元数据**，不含自动生成的赏析。

- 文本形态：上游原样（多为繁体）
- 构建版本：`demo-2026.08`

## 收录范围

| 子集 | 目录 | 条数 | 说明 |
|------|------|------|------|
| 唐诗三百首 | `poetry/tang300/` | 320 | 一首一文件 |
| 宋词三百首 | `poetry/song300/` | 280 | 一首一文件 |
| 三字经（新版） | `mengxue/sanzijing/` | 131 | 一句组一文件 + 总览 |

## 导入 Dify

1. 新建知识库 **EduMind-语文古诗**
2. 上传本目录全部 `.md`（含 `poetry/` 与 `mengxue/`）
3. 建议：混合检索 + Rerank；按标题分段
4. 应用提示词见 `prompts/system-chinese-poetry.md`

## 作者作品量（Top 10）

- 杜甫：39
- 李白：34
- 王維：29
- 吴文英：25
- 李商隱：24
- 周邦彦：22
- 晏几道：17
- 姜夔：17
- 孟浩然：15
- 柳永：13

## 三字经

- 段数：131
- 题署作者：王應麟
- 版本标签：新版

## 重新生成

```bash
python scripts/build-chinese-poetry.py
```

可选：`python scripts/build-chinese-poetry.py --simplified`
