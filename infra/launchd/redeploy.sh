#!/bin/bash
# 배포 갱신 (git pull 은 직접 먼저): 클라이언트 재빌드 → 서버 의존성 동기화 → 앱 재시작.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DOMAIN="gui/$(id -u)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

npm --prefix "$REPO/client" ci
npm --prefix "$REPO/client" run build
(cd "$REPO/server" && uv sync)

launchctl kickstart -k "$DOMAIN/com.weatherchat.app"
sleep 4
curl -s --max-time 5 http://127.0.0.1:8080/api/health || { echo "헬스체크 실패"; exit 1; }
echo
