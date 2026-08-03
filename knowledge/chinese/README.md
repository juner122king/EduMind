# 语文古诗 / 蒙学知识库

面向教培 **古诗文问答、默写接句、作者归属** 的 Demo 数据。  
原始数据来自 [chinese-poetry/chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（**MIT**），经脚本转为 RAG 友好 Markdown。

## 收录（默认）

| 子集 | 目录 | 说明 |
|------|------|------|
| 唐诗三百首 | `poetry/tang300/` | 一首一文件 |
| 宋词三百首 | `poetry/song300/` | 一首一文件（词牌 + 首句作篇名） |
| 三字经（新版） | `mengxue/sanzijing/` | 一句组一文件 + `00-总览.md` |

**不包含**：全唐诗 / 全宋诗全量、自动生成的赏析或翻译。

## 重新生成

```bash
# 仓库根目录
python scripts/build-chinese-poetry.py

# 仅三字经
python scripts/build-chinese-poetry.py --only sanzijing

# 繁→简（需 pip install opencc-python-reimplemented）
python scripts/build-chinese-poetry.py --simplified
```

JSON 缓存在 `.cache/chinese-poetry/`（已 gitignore）。生成后的 Markdown **建议提交**，便于开箱上传 Dify。

## 导入 Dify

1. 知识库 → 创建 **`EduMind-语文古诗`**  
2. 描述：唐诗三百首、宋词三百首、蒙学三字经（chinese-poetry）  
3. 上传 `knowledge/chinese/` 下全部 `.md`  
4. 混合检索 + Rerank；分段按标题或自动  
5. 聊天助手提示词：`prompts/system-chinese-poetry.md`  
6. 验收：`tests/question-bank-chinese.md`  

**请与数学库分库**，避免学科混检。

## 文本形态

- 上游多为 **繁体**；默认原样输出。  
- 大陆课堂演示可用 `--simplified`；默写对照时注意繁简差异。  
- 三字经为上游 **新版**（`sanzijing-new.json`），含较完整史纲表述，与部分坊间节本可能不同。

## 许可证与致谢

诗词与蒙学数据版权与许可遵循 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) 仓库声明（MIT）。  
转换脚本与 EduMind 工程文档可按本仓库约定使用。
