# 部署 EduMind 到 pas-hy

目标主机：`pas-hy` → `root@47.113.189.27`（HTTP，IP 访问）。

整机给 EduMind：停用「墨韵」Next.js，部署 **Dify（精简）+ 统一 BFF + 宿主机 nginx**。

> 机器约 **3.5GB 内存**。务必加 **8GB swap**，并降 Dify worker。若持续 OOM，请升配 ≥8GB。

## 0. 本机前置

- SSH 可用：`ssh pas-hy`
- 仓库已包含 `gateway/`、`deploy/`、`scripts/`
- 大模型 API Key（在 Dify 控制台配置）

## 1. 首次引导（远端环境）

**Windows PowerShell：**

```powershell
cd C:\Users\juner\githubProjects\EduMind
.\scripts\deploy-pas-hy.ps1 -Bootstrap
```

**Linux / macOS / WSL：**

```bash
./scripts/deploy-pas-hy.sh --bootstrap
```

脚本会：停 PM2 `moyun`、备份站点、创建 swap、安装 Docker。

## 2. 同步业务代码

```powershell
.\scripts\deploy-pas-hy.ps1
```

远端目录：`/opt/edumind`（不含体积巨大的 `dify/` 运行时，由服务器自行 clone）。

## 3. 在服务器上启动 Dify

```bash
ssh pas-hy
cd /opt/edumind

# 克隆 Dify（若尚无）
if [ ! -f dify/docker/docker-compose.yaml ]; then
  git clone --depth 1 https://github.com/chinese-poetry/chinese-poetry >/dev/null 2>&1 || true
  git clone --depth 1 https://github.com/langgenius/dify.git dify
fi

cd dify/docker
cp -n .env.example .env

# 合并低内存与公网 URL 片段（手工编辑亦可）
# 参考仓库 deploy/dify.env.snippet
PUBLIC=http://47.113.189.27
# 设置 CONSOLE_* APP_* SERVICE_* FILES_* 为 $PUBLIC
# EXPOSE_NGINX_PORT=8080   # 仅本机，外层 nginx 占 80
# SERVER_WORKER_AMOUNT=1
# CELERY_WORKER_AMOUNT=1
# SECRET_KEY=$(openssl rand -base64 42)

# 重要：让 Dify nginx 只绑 127.0.0.1:8080 —— 若 compose 绑定 0.0.0.0:8080 也可，
# 只要宿主机 80 由 /etc/nginx 接管。
# 修改 EXPOSE 后：
docker compose up -d
docker compose ps
```

浏览器打开 `http://47.113.189.27`（先装好第 5 步 nginx，或临时 `curl -I http://127.0.0.1:8080`）。

1. 创建管理员  
2. 配置 Chat / Embedding / Rerank  
3. 导入知识库：`/opt/edumind/knowledge/math`、`knowledge/chinese`  
4. 创建数学 / 语文助手，粘贴 `prompts/`  
5. 各应用 **API Access → 创建 API Key**（`app-...`）

详见 [scripts/setup-checklist.md](../scripts/setup-checklist.md)。

### 端口说明

| 进程 | 绑定 | 说明 |
|------|------|------|
| 宿主机 nginx | `0.0.0.0:80` | 对外唯一入口 |
| Dify nginx | `127.0.0.1:8080` 或 `0.0.0.0:8080` | 控制台 /v1 |
| Gateway | `127.0.0.1:8088` | BFF |

若 Dify 默认映射 `80:80` 与宿主机 nginx 冲突：必须把 `EXPOSE_NGINX_PORT` 改为 **8080**。

## 4. 启动 Gateway

```bash
cd /opt/edumind
cp deploy/env.gateway.example deploy/.env.gateway
# 编辑 deploy/.env.gateway：
#   EDUMIND_CLIENT_API_KEYS=...
#   DIFY_APP_KEY_MATH=app-...
#   DIFY_APP_KEY_CHINESE=app-...
#   DIFY_API_BASE=http://api:5001/v1

# 确认 Dify 网络名
docker network ls | grep -E 'docker|dify'
# 若不是 docker_default：export DIFY_NETWORK=实际名

docker compose -f deploy/docker-compose.gateway.yml --env-file deploy/.env.gateway up -d --build
docker logs -f edumind-gateway
curl -s http://127.0.0.1:8088/api/v1/health
```

## 5. 安装 nginx 配置

```bash
cp /opt/edumind/deploy/nginx/edumind.conf /etc/nginx/conf.d/edumind.conf
rm -f /etc/nginx/conf.d/moyun.conf
nginx -t && systemctl reload nginx
```

## 6. 验收

```bash
curl -s http://47.113.189.27/api/v1/health

export EDUMIND_KEY='your-client-key'
curl -s -H "Authorization: Bearer $EDUMIND_KEY" \
  http://47.113.189.27/api/v1/subjects

curl -s -X POST http://47.113.189.27/api/v1/chat \
  -H "Authorization: Bearer $EDUMIND_KEY" \
  -H "Content-Type: application/json" \
  -d '{"subject":"chinese","query":"静夜思作者？","user":"ops","response_mode":"blocking"}'
```

API 说明见 [api.md](api.md)。

## 运维

```bash
# Dify
cd /opt/edumind/dify/docker
docker compose ps
docker compose logs -f api worker
docker compose restart

# Gateway
docker compose -f /opt/edumind/deploy/docker-compose.gateway.yml logs -f
docker stats --no-stream

# 内存
free -h
```

### OOM / 很慢

1. 确认 swap：`swapon --show`  
2. `CELERY_WORKER_AMOUNT=1`、`SERVER_WORKER_AMOUNT=1`  
3. `COMPOSE_PROFILES=weaviate,postgresql`（去掉 collaboration）后 `docker compose up -d`  
4. 升配内存到 ≥8GB  

## 回滚墨韵

```bash
docker compose -f /opt/edumind/dify/docker/docker-compose.yaml down
docker compose -f /opt/edumind/deploy/docker-compose.gateway.yml down
mv /etc/nginx/conf.d/edumind.conf /etc/nginx/conf.d/edumind.conf.off
# 恢复 moyun.conf.bak-* → moyun.conf
# pm2 start /var/www/moyun ...
nginx -t && systemctl reload nginx
```
