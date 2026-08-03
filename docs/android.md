# EduMind Android 客户端

## 概览

| 项 | 说明 |
|----|------|
| 路径 | `android/` |
| 技术 | Kotlin、Jetpack Compose、Hilt、Retrofit、Room、DataStore |
| 后端 | 仅调用 Gateway `/api/v1/*`（见 [api.md](api.md)） |
| 登录 | MVP 无账号；`user = android:<uuid>` 本地生成 |

## 页面

1. **学**：学段 Chip → 学科卡片 → 知识点列表/详情  
2. **问**：流式 AI 讲解，`inputs.stage` + 问题前缀「【学段：…】」  
3. **练**：例题对照 + 错题本（Room）  
4. **我**：进度、收藏、健康检查  

## 联调

1. 重建知识索引：`python scripts/build-knowledge-index.py`  
2. 启动 Gateway，挂载 `knowledge/`，配置 `KNOWLEDGE_ROOT`  
3. App：`edumind.api.base` / `edumind.api.key`（见 `android/README.md`）  
4. 模拟器访问本机：`http://10.0.2.2:8088/`  

## 扩科

1. 在 `knowledge/<subject>/` 增加 Markdown  
2. 跑索引脚本  
3. Gateway `config.subjects()` 增加条目与 Dify App Key  
4. App 学科列表自动来自 `/catalog`，无需改 UI（`coming_soon` 变 `available`）  
