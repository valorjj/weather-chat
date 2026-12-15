#!/bin/bash
# weather-chat Mac 상시 실행 설치 (ADR-028). sudo 불필요 — 사용자 LaunchAgent.
# 사용: infra/launchd/install.sh   (이미 설치돼 있으면 재설치)
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$REPO/infra/launchd"
AGENTS="$HOME/Library/LaunchAgents"
LOGS="$HOME/Library/Logs/weather-chat"
DOMAIN="gui/$(id -u)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

UV="$(command -v uv || true)"
REDIS="$(command -v redis-server || true)"
[ -n "$UV" ] || { echo "uv 를 찾을 수 없습니다 (brew install uv)"; exit 1; }
[ -n "$REDIS" ] || { echo "redis-server 를 찾을 수 없습니다 (brew install redis)"; exit 1; }
[ -f "$REPO/server/.env" ] || echo "경고: server/.env 가 없어 mock 제공자로 동작합니다"

# 포트 충돌 점검 (수동 실행 중인 프로세스는 먼저 종료해야 한다)
for port in 6379 8080; do
  if lsof -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    # 이미 우리 서비스가 쓰는 포트면 재설치로 간주
    if ! launchctl print "$DOMAIN/com.weatherchat.app" >/dev/null 2>&1 \
       && ! launchctl print "$DOMAIN/com.weatherchat.redis" >/dev/null 2>&1; then
      echo "포트 $port 를 이미 다른 프로세스가 사용 중입니다. 먼저 종료하세요."; exit 1
    fi
  fi
done

echo "==> 클라이언트 빌드"
npm --prefix "$REPO/client" ci
npm --prefix "$REPO/client" run build

echo "==> 서버 의존성 동기화"
(cd "$REPO/server" && "$UV" sync)

mkdir -p "$AGENTS" "$LOGS"

for name in redis app worker; do
  label="com.weatherchat.$name"
  dest="$AGENTS/$label.plist"
  # 기존 서비스가 있으면 내린 뒤 다시 등록
  launchctl bootout "$DOMAIN/$label" 2>/dev/null || true
  sed -e "s#__REPO__#$REPO#g" -e "s#__HOME__#$HOME#g" \
      -e "s#__UV__#$UV#g" -e "s#__REDIS_SERVER__#$REDIS#g" \
      "$HERE/$label.plist" > "$dest"
  plutil -lint "$dest" >/dev/null
  launchctl bootstrap "$DOMAIN" "$dest"
  launchctl enable "$DOMAIN/$label"
done

sleep 4
echo "==> 상태"
for name in redis app worker; do
  state="$(launchctl print "$DOMAIN/com.weatherchat.$name" | awk '/^\tstate =/{print $3}')"
  echo "com.weatherchat.$name: ${state:-unknown}"
done
curl -s --max-time 5 http://127.0.0.1:8080/api/health || echo "(헬스체크 실패 — 로그: $LOGS)"
echo
echo "로그: $LOGS"
