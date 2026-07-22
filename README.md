# EduMind · 教培学科知识点问答 Demo

面向教培场景的 **数学知识点精准问答** 可演示工程：覆盖 **小学 / 初中 / 高中** 三学段，基于 **Dify 自托管 + RAG 知识库**，1–3 天可搭出能打动人的 Demo。

**三句话价值主张**

1. **有据可查**：答案锚定讲义与考点文档，底部可展示引用来源，而不是大模型瞎编。  
2. **学段清晰**：小、中、高分库组织，同一产品线可覆盖全龄数学辅导。  
3. **可运营**：文档更新 → 重建索引 → 立刻影响回答；附带测试集与演示话术。

## 架构一览

```
EduMind 仓库
  knowledge/math/{primary,junior,senior}  →  导入 Dify 知识库
  prompts/                                →  系统提示词
  tests/                                  →  测试问题集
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
2. 新建知识库 **「EduMind-数学（小中高）」**  
3. 上传 `knowledge/math/` 下全部 Markdown（含 primary / junior / senior）  
4. 开启 **混合检索 + Rerank**  
5. 创建聊天助手，粘贴 [prompts/system-tutor.md](prompts/system-tutor.md)  
6. 发布 WebApp，开始演示  

### 3. 用测试集验收

使用 [tests/question-bank.md](tests/question-bank.md)（≥15 题，覆盖小/中/高与边界拒答）。

调优建议见 [docs/knowledge-tuning.md](docs/knowledge-tuning.md)。

### 4. 演示

照着 **[scripts/demo-script.md](scripts/demo-script.md)** 讲：坏（纯模型）→ 好（RAG）→ 边界 → 多轮 → 后台。

## 仓库结构

```
EduMind/
├── knowledge/
│   ├── README.md                 # 元数据与清洗规范
│   ├── math/
│   │   ├── 00-index.md           # 小/中/高总目录
│   │   ├── primary/              # 小学
│   │   ├── junior/               # 初中
│   │   └── senior/               # 高中
│   └── _templates/               # 真实文档模板
├── prompts/                      # 系统提示词
├── tests/                        # 测试问题集
├── scripts/                      # bootstrap / checklist / 演示脚本
├── docs/                         # 部署、调优、真实文档导入
├── .env.example
└── README.md
```

## 知识范围（Demo 合成数据）

| 学段 | 目录 | 示例主题 |
|------|------|----------|
| 小学 | `knowledge/math/primary/` | 四则运算、分数百分数、周长面积、简易方程 |
| 初中 | `knowledge/math/junior/` | 一元二次方程、函数、相似三角形、中考考点 |
| 高中 | `knowledge/math/senior/` | 函数性质、三角、数列、直线与圆、高考易错 |

合成样例用于快速演示；替换真实讲义见 [docs/import-real-docs.md](docs/import-real-docs.md)。

## 推荐配置（效果优先）

| 项 | 建议 |
|----|------|
| 分段 | 自动分段 + 按标题；重要公式单独成段（样例已按此写） |
| 检索 | 混合检索（向量 + 全文） |
| Rerank | 开启（对考点类问题提升明显） |
| 数据质量 | **数据 > 模型 > 界面**；先保证 Markdown 结构清晰 |

## 进阶方向

- 企业微信 / 钉钉 / 飞书机器人  
- 角色权限（学员只看讲义，教务看制度 FAQ）  
- 复杂 PDF 讲义可先经 RAGFlow 解析再入 Dify  
- 对接教务系统（课时、班级）  

## 许可证

Demo 工程文档与合成样例内容可按项目需要自行约定；Dify 本体遵循其上游开源许可证。
