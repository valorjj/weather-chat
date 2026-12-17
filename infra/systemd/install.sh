#!/bin/bash
# weather-chat 모델 서버 PC(WSL) 상시 실행 설치 (ADR-192). Mac 의 infra/launchd/install.sh 대응.
#
# 사용: sudo infra/systemd/install.sh            패키지(redis, cloudflared) + 유닛 설치, Redis 만 켠다
#       sudo infra/systemd/install.sh --start    위 + 앱·워커를 켜고 부팅 자동 시작(전환 때)
#
# - 앱·워커는 --start 를 줄 때만 켠다. 전환 전에 빈 DB 로 운영 포트(8080)를 잡지 않기 위해서다.
# - cloudflared 는 패키지와 weatherchat-tunnel 유닛만 설치한다. 토큰 파일과 터널 켜기는 전환 계획서(docs/16-wsl-cutover.md)대로.
# - vllm.service 는 건드리지 않는다. 앱·워커는 After=vllm.service 로 그 뒤에 뜬다.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "sudo 로 실행하세요: sudo $0 $*"; exit 1; }
RUN_USER="${SUDO_USER:-}"
[ -n "$RUN_USER" ] && [ "$RUN_USER" != root ] || { echo "일반 사용자 셸에서 sudo 로 실행하세요(서비스를 그 사용자로 돌립니다)"; exit 1; }
START=0
[ "${1:-}" = "--start" ] && START=1

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$REPO/infra/systemd"
RUN_HOME="$(getent passwd "$RUN_USER" | cut -d: -f6)"
UV="$RUN_HOME/.local/bin/uv"
[ -x "$UV" ] || { echo "uv 가 없습니다: $UV (curl -LsSf https://astral.sh/uv/install.sh | sh)"; exit 1; }
[ -f "$REPO/server/.env" ] || echo "경고: server/.env 가 없어 mock 제공자로 동작합니다"

echo "==> 패키지(redis-server, cloudflared)"
if ! command -v redis-server >/dev/null || ! command -v cloudflared >/dev/null; then
  if ! command -v cloudflared >/dev/null; then
    install -d -m 0755 /usr/share/keyrings
    curl -fsSL https://pkg.cloudflare.com/cloudflare-public-v2.gpg -o /usr/share/keyrings/cloudflare-public-v2.gpg
    echo "deb [signed-by=/usr/share/keyrings/cloudflare-public-v2.gpg] https://pkg.cloudflare.com/cloudflared any main" \
      > /etc/apt/sources.list.d/cloudflared.list
  fi
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq redis-server cloudflared
fi
# 배포판 기본 redis-server.service 는 6379 를 잡으므로 끄고 막는다(우리 설정 infra/redis.conf 로만 돌린다)
if systemctl list-unit-files redis-server.service >/dev/null 2>&1; then
  systemctl disable --now redis-server.service 2>/dev/null || true
  systemctl mask redis-server.service >/dev/null
fi

echo "==> 유닛 설치 (tunnel 은 설치만, 켜지 않는다)"
CLOUDFLARED="$(readlink -f "$(command -v cloudflared)")"
for name in redis app worker tunnel; do
  unit="weatherchat-$name.service"
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" -e "s#__UV__#$UV#g" \
      -e "s#__CLOUDFLARED__#$CLOUDFLARED#g" "$HERE/$unit" > "/etc/systemd/system/$unit"
done
systemctl daemon-reload
for name in redis app worker tunnel; do
  systemd-analyze verify "/etc/systemd/system/weatherchat-$name.service"
done

systemctl enable --now weatherchat-redis.service
if [ "$START" -eq 1 ]; then
  systemctl enable weatherchat-app.service weatherchat-worker.service
  systemctl restart weatherchat-app.service weatherchat-worker.service
fi

sleep 4
echo "==> 상태"
for name in redis app worker tunnel; do
  printf 'weatherchat-%s: %s / %s\n' "$name" \
    "$(systemctl is-enabled "weatherchat-$name" 2>/dev/null || true)" \
    "$(systemctl is-active "weatherchat-$name" 2>/dev/null || true)"
done
redis-cli -p 6379 ping || true
if [ "$START" -eq 1 ]; then
  curl -s --max-time 5 http://127.0.0.1:8080/api/health || echo "(헬스체크 실패 — journalctl -u weatherchat-app -n 50)"
  echo
fi
echo "로그: journalctl -u weatherchat-app -u weatherchat-worker -u weatherchat-redis -f"
