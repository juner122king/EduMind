# EduMind Android

Kotlin + Jetpack Compose 客户端，对接 EduMind Gateway（RAG 知识点学习）。

## 功能

| Tab | 能力 |
|-----|------|
| **学** | 学段（小/中/高）→ 学科 → 知识点列表/详情；收藏、标记已学 |
| **问** | AI 流式讲解（SSE）+ 学段/学科切换；多轮 `conversation_id` |
| **练** | 例题对照答案、错题本 |
| **我** | 进度、收藏、设备匿名 ID、健康检查 |

首期可学：**数学**、**语文**；英语/理化等为「即将开放」骨架。

## 环境

- Android Studio Ladybug+ / JDK 17
- minSdk 26，targetSdk 35
- 本机 Android SDK（`local.properties` → `sdk.dir`）

## 配置

```bash
cd android
cp local.properties.example local.properties
# 编辑 sdk.dir

# 可选：覆盖 API（默认指向演示服 http://47.113.189.27/）
# 写入 gradle.properties 或命令行 -P：
#   edumind.api.base=http://10.0.2.2:8088/
#   edumind.api.key=your-client-key
```

| 属性 | 说明 |
|------|------|
| `edumind.api.base` | Gateway 根 URL（须以 `/` 结尾更稳妥） |
| `edumind.api.key` | `EDUMIND_CLIENT_API_KEYS` 中的客户端 Key；网关未开鉴权时可留空 |

**模拟器访问本机网关**：`http://10.0.2.2:8088/`  
**真机**：使用电脑局域网 IP 或已部署的 `http://47.113.189.27/`。

## 构建

```bash
cd android
./gradlew :app:assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

Windows:

```powershell
.\gradlew.bat :app:assembleDebug
```

## 后端依赖

1. Gateway 已部署，且挂载 `knowledge/`（含 `_index/topics.json`）  
2. 更新知识库后重建索引：

```bash
python scripts/build-knowledge-index.py
```

3. Chat 需 Dify App Key（`DIFY_APP_KEY_MATH` / `CHINESE`）；目录 API 仅依赖本地 Markdown。

详见 [docs/api.md](../docs/api.md)、[docs/android.md](../docs/android.md)。

## 安全说明

- **不要**把 Dify `app-xxx` 写进 App  
- Client API Key 仅放 `local` / CI 机密，勿提交生产 Key  
- 演示环境可能为 HTTP 明文，上架前请换 HTTPS  
