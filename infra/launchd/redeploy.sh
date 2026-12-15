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
# 제보 워커도 새 코드로(SIGTERM 로 진행 중 제보를 마치고 내려간다, ADR-175). 설치 전이면 건너뛴다
launchctl kickstart -k "$DOMAIN/com.weatherchat.worker" 2>/dev/null || echo "(워커 미설치 — install.sh 로 설치)"
sleep 4
curl -s --max-time 5 http://127.0.0.1:8080/api/health || { echo "헬스체크 실패"; exit 1; }
echo
