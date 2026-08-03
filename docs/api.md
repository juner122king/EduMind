# EduMind 统一 API（多端接入）

对外 URL（pas-hy）：`http://47.113.189.27`

| 入口 | 用途 |
|------|------|
| `/api/v1/*` | **推荐** 统一 BFF（隐藏 Dify App Key） |
| `/docs` | OpenAPI / Swagger |
| `/` | Dify 控制台与 WebApp |
| `/v1/*` | Dify 原生 Service API（需 App Key，一般仅服务端） |

## 鉴权

配置了 `EDUMIND_CLIENT_API_KEYS` 时，除 `/api/v1/health` 与 `/docs` 外需：

```http
Authorization: Bearer <client-api-key>
```

可配置多个 key（逗号分隔），便于 Web / App / 机器人分端轮换。

Dify 的 `app-xxx` 密钥 **只放在服务器** `deploy/.env.gateway`，不下发客户端。

## 端点

### `GET /api/v1/health`

无需鉴权。返回网关状态与 Dify 可达性。

### `GET /api/v1/subjects`

学科列表（含 `status`: `available` | `unconfigured` | `coming_soon`）。

### `GET /api/v1/catalog`

学段 + 学科 + 知识索引统计，供 Android 首页：

```json
{
  "stages": [
    { "id": "primary", "name": "小学", "description": "..." },
    { "id": "junior", "name": "初中", "description": "..." },
    { "id": "senior", "name": "高中", "description": "..." }
  ],
  "subjects": [
    {
      "id": "math",
      "name": "数学",
      "description": "...",
      "stages": ["primary", "junior", "senior"],
      "configured": true,
      "status": "available",
      "chat_enabled": true
    },
    {
      "id": "english",
      "name": "英语",
      "status": "coming_soon",
      "chat_enabled": false
    }
  ],
  "index": {
    "topic_count": 762,
    "practice_count": 16,
    "generated_at": "...",
    "version": "1.0"
  }
}
```

### `GET /api/v1/topics`

查询知识点目录。

| Query | 说明 |
|-------|------|
| `subject` | `math` \| `chinese` \| … |
| `stage` | `primary` \| `junior` \| `senior` |
| `type` | `knowledge` \| `example` \| `exam` |
| `chapter` | 章节名精确匹配 |
| `q` | 标题/作者模糊搜索 |

```json
{
  "count": 10,
  "chapters": [{ "name": "数与运算", "count": 3 }],
  "topics": [
    {
      "id": "math-…",
      "title": "一元二次方程",
      "subject": "math",
      "stages": ["junior"],
      "stage": "junior",
      "chapter": "方程",
      "type": "knowledge",
      "path": "math/junior/一元二次方程.md"
    }
  ]
}
```

索引由 `python scripts/build-knowledge-index.py` 生成（`knowledge/_index/topics.json`）。

### `GET /api/v1/topics/{id}`

知识点详情：元数据 + Markdown `content`（已去掉 YAML front matter）。

### `GET /api/v1/practices`

例题练习项（从「例题」类文档解析题干/结论）。

| Query | 说明 |
|-------|------|
| `subject` | 可选 |
| `stage` | 可选 |
| `topic_id` | 限定某一知识点 |

### `GET /api/v1/parameters?subject=math&user=demo-user`

代理 Dify 应用参数（开场白、推荐问题等）。

### `POST /api/v1/chat`

**Body**

```json
{
  "subject": "math",
  "query": "判别式是什么？",
  "user": "android:device-uuid",
  "conversation_id": null,
  "response_mode": "streaming",
  "inputs": {
    "stage": "junior",
    "topic_id": "math-…"
  }
}
```

| 字段 | 说明 |
|------|------|
| `subject` | `math` \| `chinese` |
| `query` | 用户问题 |
| `user` | 端侧稳定用户 ID（多轮会话维度）；App 建议 `android:<uuid>` |
| `conversation_id` | 续聊时回传；首次省略或 `null` |
| `response_mode` | `streaming`（默认，SSE）\| `blocking` |
| `inputs.stage` | 学段约束（建议传）；Dify 侧可配置同名变量 |
| `inputs.topic_id` | 可选，当前学习知识点 |

**Streaming 响应**：`Content-Type: text/event-stream`，每行 `data: {json}`，事件对齐 Dify（`message`、`message_end`、`error` 等），并带 `subject`。

**Blocking 响应**：单次 JSON，含 `answer`、`conversation_id`、`message_id`、`metadata` 等。

## curl 示例

```bash
# Health
curl -s http://47.113.189.27/api/v1/health | jq .

# Catalog
curl -s -H "Authorization: Bearer $EDUMIND_KEY" \
  http://47.113.189.27/api/v1/catalog | jq .

# Topics — 初中数学
curl -s -H "Authorization: Bearer $EDUMIND_KEY" \
  "http://47.113.189.27/api/v1/topics?subject=math&stage=junior" | jq .

# Blocking chat — 语文
curl -s -X POST http://47.113.189.27/api/v1/chat \
  -H "Authorization: Bearer $EDUMIND_KEY" \
  -H "Content-Type: application/json" \
  -d '{"subject":"chinese","query":"静夜思的作者是谁？","user":"demo-1","response_mode":"blocking","inputs":{"stage":"primary"}}' | jq .

# Streaming chat — 数学
curl -N -X POST http://47.113.189.27/api/v1/chat \
  -H "Authorization: Bearer $EDUMIND_KEY" \
  -H "Content-Type: application/json" \
  -d '{"subject":"math","query":"什么是判别式？","user":"demo-1","response_mode":"streaming","inputs":{"stage":"junior"}}'
```

## 多端接入约定

1. **所有端只调 BFF**，不要把 Dify App Key 写进前端或 App。  
2. 每个登录用户映射稳定 `user` 字符串（如 `wx:openid`、`android:<uuid>`）。  
3. 学科切换改 `subject` 即可；后续扩科在网关配置新 key + `subjects()` 列表。  
4. 流式：Web 用 `EventSource`/`fetch` 读 SSE；移动端用分块 HTTP。  
5. 引用/归属：blocking / `message_end` 的 `metadata` 中含 Dify 检索片段；端上按需展示。  
6. 知识点浏览走 `/topics`；AI 讲解走 `/chat`；进度/收藏/错题本由客户端本地存储（MVP）。

## 后续可扩展（未实现）

- `GET /api/v1/conversations` 会话列表  
- 按端限流 / 配额  
- 企微/钉钉 webhook 适配器  
- HTTPS + 域名  
- 云同步学习进度  
