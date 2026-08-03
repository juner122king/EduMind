# Deploy EduMind to pas-hy from Windows PowerShell (uses scp/ssh; tar stream if no rsync).
# Usage:
#   .\scripts\deploy-pas-hy.ps1
#   .\scripts\deploy-pas-hy.ps1 -Bootstrap

param(
    [string]$SshHost = "pas-hy",
    [string]$RemoteDir = "/opt/edumind",
    [switch]$Bootstrap
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

Write-Host "==> Deploy EduMind -> ${SshHost}:${RemoteDir}"
Write-Host "    Source: $RepoRoot"

if ($Bootstrap) {
    Write-Host "==> Remote bootstrap"
    scp "$RepoRoot\scripts\remote-bootstrap.sh" "${SshHost}:/tmp/edumind-remote-bootstrap.sh"
    ssh $SshHost "bash /tmp/edumind-remote-bootstrap.sh"
}

ssh $SshHost "mkdir -p $RemoteDir"

# Prefer rsync if available (Git Bash / cwRsync)
$rsync = Get-Command rsync -ErrorAction SilentlyContinue
if ($rsync) {
    Write-Host "==> rsync"
    & rsync -az --delete `
        --exclude '.git/' `
        --exclude '.cache/' `
        --exclude 'dify/' `
        --exclude '.venv/' `
        --exclude '**/__pycache__/' `
        --exclude 'node_modules/' `
        --exclude '.env' `
        --exclude 'deploy/.env.gateway' `
        --exclude '*.pem' `
        "$RepoRoot/" `
        "${SshHost}:${RemoteDir}/"
} else {
    Write-Host "==> tar+ssh (no rsync)"
    $tmp = Join-Path $env:TEMP "edumind-deploy.tgz"
    if (Test-Path $tmp) { Remove-Item $tmp -Force }
    # Use tar (Windows 10+)
    Push-Location $RepoRoot
    tar -czf $tmp `
        --exclude=.git `
        --exclude=.cache `
        --exclude=dify `
        --exclude=.venv `
        --exclude=node_modules `
        --exclude=__pycache__ `
        .
    Pop-Location
    scp $tmp "${SshHost}:/tmp/edumind-deploy.tgz"
    ssh $SshHost "mkdir -p $RemoteDir && tar -xzf /tmp/edumind-deploy.tgz -C $RemoteDir && rm -f /tmp/edumind-deploy.tgz"
    Remove-Item $tmp -Force -ErrorAction SilentlyContinue
}

Write-Host "==> Sync complete. Follow docs/deploy-pas-hy.md for Dify + gateway + nginx."
