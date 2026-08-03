# Dify 操作 Checklist（EduMind）

按顺序勾选。预计首次配置 30–60 分钟（不含 Docker 拉镜像时间）。  
含 **数学** 与可选 **语文古诗** 两条线。
## 0. 环境

- [ ] Docker Desktop 已启动，资源 ≥ 8GB RAM  
- [ ] 已运行 `scripts/bootstrap-dify.ps1` 或 `bootstrap-dify.sh`  
- [ ] `cd dify/docker && docker compose up -d` 成功  
- [ ] 浏览器打开 http://localhost ，完成管理员注册  
- [ ] 准备好 Chat + Embedding API Key（Rerank 强烈建议）

## 1. 配置模型供应商

路径：设置 → 模型供应商（不同版本文案可能为「模型提供商」）

- [ ] 添加 **对话模型**（如 DeepSeek / 通义 / GPT 兼容）并设为默认  
- [ ] 添加 **Embedding 模型** 并设为默认  
- [ ] （推荐）添加 **Rerank 模型**  
- [ ] 用「测试连通」确认可用  

备忘：具体模型名与 Base URL 记在本地 `.env` 注释中，勿提交密钥。

## 2. 创建知识库

- [ ] 知识库 → 创建知识库  
- [ ] 名称：`EduMind-数学（小中高）`  
- [ ] 描述：小学 / 初中 / 高中数学知识点、考点与例题（演示合成数据）  

### 导入文档

- [ ] 上传 `knowledge/math/` 下全部 `.md`（含子目录 primary、junior、senior 与 `00-index.md`）  
- [ ] 分段设置建议：  
  - 模式：自动分段与清洗  
  - 或按标题分段（Markdown 标题层级清晰时优先）  
  - 分段最大长度可先用默认，召回差再调（见 `docs/knowledge-tuning.md`）  
- [ ] 索引方式：高质量（若有选项）  
- [ ] 等待全部文档状态为「可用 / 索引完成」  

### 检索设置

- [ ] 检索模式：**混合检索**（向量 + 全文）  
- [ ] TopK：先 3–5  
- [ ] Score 阈值：先默认，幻觉多再略调高  
- [ ] **开启 Rerank**（已配置 Rerank 模型时）  
- [ ] 用知识库「召回测试」试问：`一元二次方程的判别式`，确认命中 `junior` 相关片段  

## 3. 创建应用（聊天助手）

- [ ] 工作室 → 创建应用 → **聊天助手**（或专家模式等价能力）  
- [ ] 名称：`学科知识点助手`  
- [ ] 编排中添加「知识库」节点/引用，关联 `EduMind-数学（小中高）`  
- [ ] 系统提示词：粘贴 `prompts/system-tutor.md` 中「可复制正文」  
- [ ] 开场白与推荐问题：同文件「开场白」「推荐开场问题」  
- [ ] 开启引用与归属（Citation）展示  
- [ ] 选择默认对话模型，温度建议 0.1–0.4（更稳）  

## 4. 发布与冒烟

- [ ] 调试对话跑通 A4、A7、D1（见 `tests/question-bank.md`）  
- [ ] 发布 → 运行 WebApp  
- [ ] 复制 WebApp 链接用于演示  

## 5. 验收清单

- [ ] 小学题（A2/A3）学段正确  
- [ ] 初中判别式（A4/B2）公式正确且有引用  
- [ ] 高中数列（A7/A8）公式正确  
- [ ] 对比题（C1）有结构  
- [ ] 退费题（D1）拒答  
- [ ] 多轮（E1）不丢上下文  

全部勾选后，即可按 `scripts/demo-script.md` 对外演示。

---

## 6. （可选）语文古诗知识库

数据：`knowledge/chinese/`（唐诗三百首 + 宋词三百首 + 三字经）。  
若目录为空或需刷新：`python scripts/build-chinese-poetry.py`

### 创建知识库

- [ ] 知识库 → 创建知识库  
- [ ] 名称：`EduMind-语文古诗`  
- [ ] 描述：唐诗三百首、宋词三百首、蒙学三字经（chinese-poetry，MIT）  
- [ ] **不要**与数学库合并为同一库（避免混检）

### 导入文档

- [ ] 上传 `knowledge/chinese/` 下全部 `.md`（含 `poetry/tang300`、`poetry/song300`、`mengxue/sanzijing`、`00-index.md`）  
- [ ] 分段：按标题或自动分段  
- [ ] 等待索引完成  

### 检索设置

- [ ] 混合检索 + TopK 3–5 + **Rerank**  
- [ ] 召回测试：  
  - `静夜思` 或 `靜夜思` → 李白  
  - `白日依山尽` / `白日依山盡` → 登鹳雀楼  
  - `人之初` → 三字经第 1 段  
  - `驿外断桥边` → 陆游 卜算子  

### 创建应用

- [ ] 聊天助手名称：`语文古诗文助手`  
- [ ] 仅关联 `EduMind-语文古诗`  
- [ ] 提示词：粘贴 `prompts/system-chinese-poetry.md` 可复制正文  
- [ ] 开场白与推荐问题：同文件  
- [ ] 开启 Citation；温度 0.1–0.4  

### 验收

- [ ] A1 静夜思作者与全文（`tests/question-bank-chinese.md`）  
- [ ] C1 三字经「人之初」接句  
- [ ] B1 陆游卜算子原文  
- [ ] D2 数学题拒答 / 说明非本库  
- [ ] 多轮 E1 或 E2 连贯  

说明与致谢：`knowledge/chinese/README.md`。