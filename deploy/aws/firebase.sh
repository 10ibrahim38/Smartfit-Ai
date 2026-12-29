#!/bin/bash
# Runs on the server as root: saves the Firebase web app settings (public values, not secrets) and restarts the app.
#   firebase.sh <projectId> <apiKey> <authDomain> <appId>
set -euo pipefail
[ $# -eq 4 ] || { echo "Usage: firebase.sh <projectId> <apiKey> <authDomain> <appId>"; exit 1; }
cd /opt/smartfit/deploy/aws
umask 077
sed -i '/^FIREBASE_/d' .env
printf 'FIREBASE_PROJECT_ID=%s\nFIREBASE_API_KEY=%s\nFIREBASE_AUTH_DOMAIN=%s\nFIREBASE_APP_ID=%s\n' "$1" "$2" "$3" "$4" >> .env
docker compose up -d app
