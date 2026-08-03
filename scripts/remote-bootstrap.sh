#!/usr/bin/env bash
# Run ON pas-hy as root: bootstrap Docker, swap, dirs; stop moyun.
# Usage: bash scripts/remote-bootstrap.sh

set -euo pipefail

PUBLIC_IP="${PUBLIC_IP:-47.113.189.27}"
EDUMIND_ROOT="${EDUMIND_ROOT:-/opt/edumind}"
SWAP_GB="${SWAP_GB:-8}"

echo "==> EduMind remote bootstrap on $(hostname) (${PUBLIC_IP})"

# --- stop moyun ---
if command -v pm2 >/dev/null 2>&1; then
  echo "==> Stopping PM2 moyun (if present)"
  pm2 stop moyun 2>/dev/null || true
  pm2 delete moyun 2>/dev/null || true
  pm2 save --force 2>/dev/null || true
fi

if [[ -d /var/www/moyun ]]; then
  BAK="/var/www/moyun.bak-$(date +%Y%m%d)"
  if [[ ! -d "${BAK}" ]]; then
    echo "==> Backup /var/www/moyun -> ${BAK}"
    cp -a /var/www/moyun "${BAK}"
  fi
fi

if [[ -f /etc/nginx/conf.d/moyun.conf ]]; then
  echo "==> Disable moyun nginx conf"
  mv /etc/nginx/conf.d/moyun.conf "/etc/nginx/conf.d/moyun.conf.bak-$(date +%Y%m%d)" || true
fi

# --- swap ---
if ! swapon --show | grep -q .; then
  echo "==> Creating ${SWAP_GB}G swapfile"
  if [[ ! -f /swapfile ]]; then
    fallocate -l "${SWAP_GB}G" /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=$((SWAP_GB * 1024))
    chmod 600 /swapfile
    mkswap /swapfile
  fi
  swapon /swapfile || true
  if ! grep -q '/swapfile' /etc/fstab; then
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
  fi
  sysctl vm.swappiness=10 >/dev/null
  if ! grep -q 'vm.swappiness' /etc/sysctl.conf 2>/dev/null; then
    echo 'vm.swappiness=10' >> /etc/sysctl.conf
  fi
else
  echo "==> Swap already active"
  swapon --show
fi

# --- docker ---
if ! command -v docker >/dev/null 2>&1; then
  echo "==> Installing Docker"
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y yum-utils device-mapper-persistent-data lvm2 || true
    # Prefer distro docker if available
    dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin 2>/dev/null \
      || dnf install -y docker docker-compose 2>/dev/null \
      || true
  fi
  if ! command -v docker >/dev/null 2>&1; then
    curl -fsSL https://get.docker.com | sh
  fi
  systemctl enable --now docker
else
  echo "==> Docker already installed: $(docker --version)"
  systemctl enable --now docker 2>/dev/null || true
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "==> Ensure docker compose plugin"
  dnf install -y docker-compose-plugin 2>/dev/null || true
fi

mkdir -p "${EDUMIND_ROOT}"
echo "==> Ready. Next: sync repo to ${EDUMIND_ROOT} and run deploy steps."
free -h
docker --version
docker compose version || true
