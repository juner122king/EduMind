# EduMind Gateway

Lightweight FastAPI BFF in front of Dify Service API for multi-client access (Web / App / bots).

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/health` | no | Liveness + Dify probe |
| GET | `/api/v1/subjects` | optional | Subject catalog |
| GET | `/api/v1/catalog` | optional | Stages + subjects + index stats |
| GET | `/api/v1/topics` | optional | Knowledge topic list (`subject`, `stage`, `type`, `q`) |
| GET | `/api/v1/topics/{id}` | optional | Topic markdown detail |
| GET | `/api/v1/practices` | optional | Practice items from examples |
| GET | `/api/v1/parameters?subject=` | optional | App opening / suggested questions |
| POST | `/api/v1/chat` | optional | Chat (SSE streaming default); pass `inputs.stage` |
| GET | `/docs` | no | OpenAPI UI |

Set `KNOWLEDGE_ROOT` to the `knowledge/` directory (Docker default `/knowledge`).
Rebuild the index after content changes:

```bash
python scripts/build-knowledge-index.py
```

Auth is enabled when `EDUMIND_CLIENT_API_KEYS` is non-empty (`Authorization: Bearer <key>`).

## Local run

```bash
cd gateway
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
export DIFY_API_BASE=http://localhost/v1
export DIFY_APP_KEY_MATH=app-xxx
export DIFY_APP_KEY_CHINESE=app-yyy
export EDUMIND_CLIENT_API_KEYS=dev-key
uvicorn app.main:app --reload --port 8088
```

## Docker

```bash
docker build -t edumind-gateway .
docker run --rm -p 8088:8088 --env-file ../deploy/env.gateway.example edumind-gateway
```

See [docs/api.md](../docs/api.md) and [docs/deploy-pas-hy.md](../docs/deploy-pas-hy.md).
