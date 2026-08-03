# EduMind · 教培学科知识点问答 Demo

面向教培场景的 **学科知识点精准问答** 可演示工程：默认含 **数学（小/中/高）** 与 **语文古诗（唐诗/宋词/三字经）**，基于 **Dify 自托管 + RAG 知识库**，1–3 天可搭出能打动人的 Demo。

**三句话价值主张**

1. **有据可查**：答案锚定讲义、考点与诗文原文，底部可展示引用来源，而不是大模型瞎编。  
2. **分库清晰**：数学按学段、语文按诗文/蒙学分目录；同一产品线可扩多学科。  
3. **可运营**：文档更新 → 重建索引 → 立刻影响回答；附带测试集与演示话术。
## 架构一览

```
EduMind 仓库
  knowledge/math/{primary,junior,senior}   →  Dify「EduMind-数学」
  knowledge/chinese/{poetry,mengxue}       →  Dify「EduMind-语文古诗」
  prompts/                                 →  系统提示词（分学科）
  tests/                                   →  测试问题集
        ↓
  Dify (Docker)  知识库检索 + 聊天助手 + 引用
        ↓
  LLM / Embedding（DeepSeek、通义、Qwen、OpenAI 兼容等）
```
## 快速开始

### 前置条件

- Docker Desktop（建议内存 **≥ 8GB**，磁盘 **≥ 20GB**）
- Git
- 至少一个大模型 API Key（Chat + Embedding；Rerank 强烈建议）

### 1. 启动 Dify

**Windows (PowerShell)：**

```powershell
cd C:\Users\juner\githubProjects\EduMind
.\scripts\bootstrap-dify.ps1
# 编辑 dify\docker\.env 后：
.\scripts\bootstrap-dify.ps1 -Start
```

**macOS / Linux：**

```bash
chmod +x scripts/bootstrap-dify.sh
./scripts/bootstrap-dify.sh
# 编辑 dify/docker/.env 后：
./scripts/bootstrap-dify.sh --start
```

浏览器打开 **http://localhost**，完成管理员账号初始化。

详细说明见 [docs/deploy-dify.md](docs/deploy-dify.md)。

### 2. 配置模型与知识库

按 **[scripts/setup-checklist.md](scripts/setup-checklist.md)** 逐步操作：

1. 在 Dify 配置 Chat / Embedding /（可选）Rerank  
2. 新建知识库 **「EduMind-数学（小中高）」**，上传 `knowledge/math/`  
3. （可选）新建 **「EduMind-语文古诗」**，上传 `knowledge/chinese/`（唐诗/宋词/三字经）  
4. 开启 **混合检索 + Rerank**  
5. 创建聊天助手：数学用 [prompts/system-tutor.md](prompts/system-tutor.md)；语文用 [prompts/system-chinese-poetry.md](prompts/system-chinese-poetry.md)  
6. 发布 WebApp，开始演示  

语文库若需重新从上游生成：

```bash
python scripts/build-chinese-poetry.py
```

数据源：[chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（MIT）。说明见 [knowledge/chinese/README.md](knowledge/chinese/README.md)。

### 3. 用测试集验收

- 数学：[tests/question-bank.md](tests/question-bank.md)（≥15 题，小/中/高与边界拒答）  
- 语文：[tests/question-bank-chinese.md](tests/question-bank-chinese.md)（唐诗/宋词/三字经与边界）

调优建议见 [docs/knowledge-tuning.md](docs/knowledge-tuning.md)。
### 4. 演示

照着 **[scripts/demo-script.md](scripts/demo-script.md)** 讲：坏（纯模型）→ 好（RAG）→ 边界 → 多轮 → 后台。

### 5. 远程部署（pas-hy）与多端 API

将整栈部署到 `pas-hy`（`47.113.189.27`），并暴露统一 BFF：

- 部署步骤：[docs/deploy-pas-hy.md](docs/deploy-pas-hy.md)
- 多端 API：[docs/api.md](docs/api.md)（`/api/v1/chat` 等）
- 网关代码：`gateway/`

```powershell
.\scripts\deploy-pas-hy.ps1 -Bootstrap   # 首次
.\scripts\deploy-pas-hy.ps1              # 同步代码
```

对外推荐入口：`http://47.113.189.27/api/v1/*`（客户端不持有 Dify App Key）。

### 6. Android 客户端

Kotlin + Jetpack Compose 应用：学段（小/中/高）→ 学科 → 知识点学习、AI 讲解、练习与进度。

- 工程：[`android/`](android/)
- 说明：[docs/android.md](docs/android.md)
- 知识索引（目录 API 依赖）：`python scripts/build-knowledge-index.py`
- 构建：`cd android && ./gradlew :app:assembleDebug`

## 仓库结构

```
EduMind/
├── android/                      # Kotlin Compose 客户端
├── knowledge/                    # 数学 / 语文知识库 Markdown + _index/
├── prompts/                      # 系统提示词
├── tests/                        # 测试问题集
├── gateway/                      # 统一 BFF（FastAPI：chat + catalog/topics）
├── deploy/                       # nginx / compose / 环境模板
├── scripts/                      # bootstrap / 部署 / 知识索引
├── docs/                         # 部署、API、Android、调优
├── .env.example
└── README.md
```

## 知识范围

### 数学（Demo 合成数据）

| 学段 | 目录 | 示例主题 |
|------|------|----------|
| 小学 | `knowledge/math/primary/` | 四则运算、分数百分数、周长面积、简易方程 |
| 初中 | `knowledge/math/junior/` | 一元二次方程、函数、相似三角形、中考考点 |
| 高中 | `knowledge/math/senior/` | 函数性质、三角、数列、直线与圆、高考易错 |

### 语文古诗 / 蒙学（chinese-poetry 转换）

| 子集 | 目录 | 说明 |
|------|------|------|
| 唐诗三百首 | `knowledge/chinese/poetry/tang300/` | 一首一文件 |
| 宋词三百首 | `knowledge/chinese/poetry/song300/` | 一首一文件 |
| 三字经（新版） | `knowledge/chinese/mengxue/sanzijing/` | 一句组一文件 |

数学合成样例可替换为真实讲义：[docs/import-real-docs.md](docs/import-real-docs.md)。  
古诗数据许可见上游 MIT 与 [knowledge/chinese/README.md](knowledge/chinese/README.md)。
## 推荐配置（效果优先）

| 项 | 建议 |
|----|------|
| 分段 | 自动分段 + 按标题；重要公式单独成段（样例已按此写） |
| 检索 | 混合检索（向量 + 全文） |
| Rerank | 开启（对考点类问题提升明显） |
| 数据质量 | **数据 > 模型 > 界面**；先保证 Markdown 结构清晰 |

## Android 能力摘要

| Tab | 功能 |
|-----|------|
| 学 | 小学/初中/高中 → 学科 → 知识点详情（Markdown） |
| 问 | RAG 流式问答，传 `inputs.stage` |
| 练 | 例题对照答案 + 本地错题本 |
| 我 | 收藏、已学进度、设备匿名 ID |

首期可学：**数学、语文**；英语/理化等学科入口为「即将开放」骨架。Gateway 扩展见 [docs/api.md](docs/api.md) 的 `/catalog`、`/topics`、`/practices`。

## 进阶方向

- 企业微信 / 钉钉 / 飞书机器人  
- 角色权限（学员只看讲义，教务看制度 FAQ）  
- 复杂 PDF 讲义可先经 RAGFlow 解析再入 Dify  
- 对接教务系统（课时、班级）  

## 许可证

- Demo 工程文档与数学合成样例可按项目需要自行约定  
- 语文古诗 / 三字经原文数据来自 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry)（MIT）  
- Dify 本体遵循其上游开源许可证  
