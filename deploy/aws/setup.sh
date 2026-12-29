#!/bin/bash
# Runs on the server as root: installs Docker, gets the code, builds and starts SmartFit AI. Safe to run again.
#   setup.sh [branch]            install, or update to the latest code
# Log of the first run: /var/log/cloud-init-output.log
set -euo pipefail
BRANCH="${1:-main}"
REPO=https://github.com/10ibrahim38/Smartfit-Ai.git
DIR=/opt/smartfit

if ! command -v docker >/dev/null; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q
  apt-get install -yq docker.io docker-compose-v2 docker-buildx git curl
fi

# The server has 2 GB of memory; building the dashboard needs more for a short time.
if [ ! -f /swapfile ]; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

[ -d "$DIR/.git" ] || git clone -q "$REPO" "$DIR"
git -C "$DIR" fetch -q origin "$BRANCH"
git -C "$DIR" checkout -q -B "$BRANCH" FETCH_HEAD

cd "$DIR/deploy/aws"
umask 077
touch .env
grep -q '^DB_PASSWORD=' .env || echo "DB_PASSWORD=$(openssl rand -hex 24)" >> .env

# Free HTTPS name for the server's fixed IP address, e.g. 1-2-3-4.sslip.io
TOKEN=$(curl -sf -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 300')
IP=$(curl -sf http://169.254.169.254/latest/meta-data/public-ipv4 -H "X-aws-ec2-metadata-token: $TOKEN")
sed -i '/^SITE_HOST=/d' .env
echo "SITE_HOST=${IP//./-}.sslip.io" >> .env

# One image at a time, to stay within the memory.
docker compose build measurement
docker compose build app
docker compose up -d --remove-orphans
docker image prune -f >/dev/null
echo "SMARTFIT READY: https://${IP//./-}.sslip.io"
