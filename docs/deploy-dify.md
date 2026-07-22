# Dify 自托管部署说明（EduMind）

## 系统要求

| 项 | 建议 |
|----|------|
| 内存 | ≥ 8GB（Docker 可用内存） |
| 磁盘 | ≥ 20GB 可用 |
| 软件 | Docker + Docker Compose v2、Git |
| 网络 | 可拉取 Docker 镜像与（可选）克隆 GitHub |

Windows 请使用 Docker Desktop，并确保 WSL2 后端正常。

## 一键引导

### Windows PowerShell

```powershell
cd <EduMind仓库根目录>
.\scripts\bootstrap-dify.ps1
# 按需编辑 dify\docker\.env
.\scripts\bootstrap-dify.ps1 -Start
```

### macOS / Linux

```bash
cd <EduMind仓库根目录>
chmod +x scripts/bootstrap-dify.sh
./scripts/bootstrap-dify.sh
# 按需编辑 dify/docker/.env
./scripts/bootstrap-dify.sh --start
```

脚本会：

1. 将官方仓库 `langgenius/dify` 浅克隆到 `dify/`（已被 `.gitignore`）  
2. 从 `dify/docker/.env.example` 生成 `.env`  
3. 可选直接 `docker compose up -d`

## 手动步骤（等价）

```bash
git clone --depth 1 https://github.com/langgenius/dify.git dify
cd dify/docker
cp .env.example .env
# 编辑 .env：SECRET_KEY、端口等
docker compose up -d
```

浏览器访问：`http://localhost`（若修改了 `EXPOSE_NGINX_PORT` 则带端口）。

首次访问会要求创建管理员账号。

## 配置模型

模型 API **不一定** 写在 `.env` 里；多数情况在 Web 控制台「模型供应商」中配置：

- Chat：DeepSeek / 通义 Qwen / OpenAI 兼容  
- Embedding：与 Chat 可同厂商或兼容接口  
- Rerank：建议配置以提升考点类召回  

仓库根目录 `.env.example` 仅作密钥备忘模板，**不要提交真实 Key**。

## 常用运维命令

在 `dify/docker` 目录：

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f worker
docker compose down
docker compose up -d
```

## 故障排查

| 现象 | 处理 |
|------|------|
| 端口 80 占用 | 修改 `.env` 中 `EXPOSE_NGINX_PORT`，例如 8080，访问 http://localhost:8080 |
| 容器反复重启 | `docker compose logs` 查看 postgres/redis/api；检查磁盘与内存 |
| 拉镜像慢 | 配置 Docker 镜像加速；或在可访问环境预拉 |
| Windows 文件共享 | Docker Desktop → Settings → Resources 确认磁盘共享 |
| 克隆 GitHub 失败 | 手动下载 Release 源码解压为 `dify/`，保证存在 `dify/docker/docker-compose.yaml` |

## 与本仓库的关系

- **业务资产**（知识库 Markdown、提示词、测试集、演示脚本）在 EduMind 仓库维护。  
- **运行时** Dify 在 `dify/` 目录，默认不进入 Git。  
- 团队共享时：提交 EduMind 文档与样例；各自本地 bootstrap Dify 并导入知识库。

下一步：[setup-checklist.md](../scripts/setup-checklist.md)
