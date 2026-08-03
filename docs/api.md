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

```json
{
  "subjects": [
    { "id": "math", "name": "数学", "description": "...", "configured": true },
    { "id": "chinese", "name": "语文古诗", "description": "...", "configured": true }
  ]
}
```

### `GET /api/v1/parameters?subject=math&user=demo-user`

代理 Dify 应用参数（开场白、推荐问题等）。

### `POST /api/v1/chat`

**Body**

```json
{
  "subject": "math",
  "query": "判别式是什么？",
  "user": "client-user-001",
  "conversation_id": null,
  "response_mode": "streaming",
  "inputs": {}
}
```

| 字段 | 说明 |
|------|------|
| `subject` | `math` \| `chinese` |
| `query` | 用户问题 |
| `user` | 端侧稳定用户 ID（多轮会话维度） |
| `conversation_id` | 续聊时回传；首次省略或 `null` |
| `response_mode` | `streaming`（默认，SSE）\| `blocking` |

**Streaming 响应**：`Content-Type: text/event-stream`，每行 `data: {json}`，事件对齐 Dify（`message`、`message_end`、`error` 等），并带 `subject`。

**Blocking 响应**：单次 JSON，含 `answer`、`conversation_id`、`message_id`、`metadata` 等。

## curl 示例

```bash
# Health
curl -s http://47.113.189.27/api/v1/health | jq .

# Subjects
curl -s -H "Authorization: Bearer $EDUMIND_KEY" \
  http://47.113.189.27/api/v1/subjects | jq .

# Blocking chat — 语文
curl -s -X POST http://47.113.189.27/api/v1/chat \
  -H "Authorization: Bearer $EDUMIND_KEY" \
  -H "Content-Type: application/json" \
  -d '{"subject":"chinese","query":"静夜思的作者是谁？","user":"demo-1","response_mode":"blocking"}' | jq .

# Streaming chat — 数学
curl -N -X POST http://47.113.189.27/api/v1/chat \
  -H "Authorization: Bearer $EDUMIND_KEY" \
  -H "Content-Type: application/json" \
  -d '{"subject":"math","query":"什么是判别式？","user":"demo-1","response_mode":"streaming"}'
```

## 多端接入约定

1. **所有端只调 BFF**，不要把 Dify App Key 写进前端或 App。  
2. 每个登录用户映射稳定 `user` 字符串（如 `wx:openid`、`app:uid`）。  
3. 学科切换改 `subject` 即可；后续扩科在网关配置新 key + `subjects()` 列表。  
4. 流式：Web 用 `EventSource`/`fetch` 读 SSE；移动端用分块 HTTP。  
5. 引用/归属：blocking 响应 `metadata` 中含 Dify 检索片段；端上按需展示。  

## 后续可扩展（未实现）

- `GET /api/v1/conversations` 会话列表  
- 按端限流 / 配额  
- 企微/钉钉 webhook 适配器  
- HTTPS + 域名  
