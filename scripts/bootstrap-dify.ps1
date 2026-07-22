# EduMind: bootstrap official Dify docker stack (Windows PowerShell)
# Usage:
#   .\scripts\bootstrap-dify.ps1
#   .\scripts\bootstrap-dify.ps1 -Start
#   .\scripts\bootstrap-dify.ps1 -DifyVersion 1.0.0

param(
    [string]$DifyVersion = "main",
    [switch]$Start,
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
$DifyDir = Join-Path $RepoRoot "dify"
$DockerDir = Join-Path $DifyDir "docker"

Write-Host "==> EduMind Dify bootstrap" -ForegroundColor Cyan
Write-Host "    Repo: $RepoRoot"
Write-Host "    Target: $DifyDir (ref: $DifyVersion)"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "未检测到 docker。请先安装并启动 Docker Desktop。"
}

if (-not (Test-Path $DifyDir)) {
    Write-Host "==> Cloning langgenius/dify ..."
    git clone --depth 1 --branch $DifyVersion https://github.com/langgenius/dify.git $DifyDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host "指定 branch/tag 失败，尝试默认 clone 后 checkout..." -ForegroundColor Yellow
        git clone --depth 1 https://github.com/langgenius/dify.git $DifyDir
        Push-Location $DifyDir
        git fetch --depth 1 origin $DifyVersion
        git checkout $DifyVersion 2>$null
        Pop-Location
    }
    Set-Content -Path (Join-Path $RepoRoot ".dify-version") -Value $DifyVersion
} else {
    Write-Host "==> 已存在 dify/ 目录，跳过 clone。如需更新请手动 git pull。" -ForegroundColor Yellow
}

if (-not (Test-Path $DockerDir)) {
    Write-Error "未找到 $DockerDir ，请确认 Dify 仓库结构完整。"
}

$EnvFile = Join-Path $DockerDir ".env"
$EnvExample = Join-Path $DockerDir ".env.example"
if (-not (Test-Path $EnvFile)) {
    if (Test-Path $EnvExample) {
        Copy-Item $EnvExample $EnvFile
        Write-Host "==> 已从 .env.example 生成 dify/docker/.env ，请按需修改 SECRET_KEY 等。" -ForegroundColor Green
    } else {
        Write-Error "缺少 $EnvExample"
    }
} else {
    Write-Host "==> 已存在 dify/docker/.env"
}

Write-Host ""
Write-Host "下一步：" -ForegroundColor Cyan
Write-Host "  1. 编辑 dify/docker/.env （至少检查端口与密钥）"
Write-Host "  2. cd dify/docker"
Write-Host "  3. docker compose up -d"
Write-Host "  4. 浏览器打开 http://localhost 完成管理员初始化"
Write-Host "  5. 按 scripts/setup-checklist.md 导入 knowledge/ 并创建应用"
Write-Host "详见 docs/deploy-dify.md"
Write-Host ""

if ($Start) {
    Write-Host "==> docker compose up -d ..." -ForegroundColor Cyan
    Push-Location $DockerDir
    docker compose up -d
    $code = $LASTEXITCODE
    Pop-Location
    if ($code -ne 0) { exit $code }
    Write-Host "==> 已启动。查看日志: cd dify/docker; docker compose logs -f" -ForegroundColor Green
}
