#!/bin/bash
# weather-chat 모니터링(Prometheus + Grafana) 설치 — 모델 서버 PC(WSL), docker 없이 (ADR-195).
# 사용: sudo infra/systemd/install-monitoring.sh   (다시 실행해도 된다: 받은 바이너리는 재사용, 유닛만 갱신)
#
# - 공식 배포본을 고정 버전으로 받아 sha256 을 확인하고 /opt/weatherchat-monitoring 에 푼다.
# - 수집 대상(targets/vllm.json)과 Grafana 관리자 비밀번호 파일(infra/monitoring/.env)은 gen-targets.sh 가 만든다(값 미출력).
# - 포트는 127.0.0.1 전용: Prometheus 9090, Grafana 3000. 데이터: /var/lib/weatherchat-{prometheus,grafana}.
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "sudo 로 실행하세요: sudo $0"; exit 1; }
RUN_USER="${SUDO_USER:-}"
[ -n "$RUN_USER" ] && [ "$RUN_USER" != root ] || { echo "일반 사용자 셸에서 sudo 로 실행하세요"; exit 1; }

PROM_VER=3.5.0     # Mac 컨테이너(prom/prometheus:v3.5.0)와 같은 버전
GRAF_VER=12.1.1    # Mac 컨테이너(grafana/grafana-oss:12.1.1)와 같은 버전
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$REPO/infra/systemd"
OPT=/opt/weatherchat-monitoring
PROM="$OPT/prometheus-$PROM_VER.linux-amd64"
GRAF="$OPT/grafana-$GRAF_VER"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

for port in 9090 3000; do
  if ss -ltn "sport = :$port" | grep -q LISTEN \
     && ! systemctl is-active -q weatherchat-prometheus weatherchat-grafana 2>/dev/null; then
    echo "포트 $port 를 다른 프로세스가 쓰고 있습니다. 먼저 종료하세요."; exit 1
  fi
done

install -d -m 0755 "$OPT"
if [ ! -x "$PROM/prometheus" ]; then
  echo "==> Prometheus $PROM_VER 받기"
  f="prometheus-$PROM_VER.linux-amd64.tar.gz"
  base="https://github.com/prometheus/prometheus/releases/download/v$PROM_VER"
  curl -fsSL "$base/$f" -o "$TMP/$f"
  curl -fsSL "$base/sha256sums.txt" -o "$TMP/sums"
  (cd "$TMP" && grep " $f\$" sums | sha256sum -c -)
  tar -xzf "$TMP/$f" -C "$OPT"
fi
if [ ! -x "$GRAF/bin/grafana" ]; then
  echo "==> Grafana $GRAF_VER 받기"
  f="grafana-$GRAF_VER.linux-amd64.tar.gz"
  base="https://dl.grafana.com/oss/release"
  curl -fsSL "$base/$f" -o "$TMP/$f"
  echo "$(curl -fsSL "$base/$f.sha256")  $f" > "$TMP/sum"
  (cd "$TMP" && sha256sum -c sum)
  tar -xzf "$TMP/$f" -C "$OPT"
fi
chown -R root:root "$OPT"

echo "==> 수집 대상·Grafana 비밀번호 파일"
sudo -u "$RUN_USER" "$REPO/infra/monitoring/gen-targets.sh"
"$PROM/promtool" check config "$REPO/infra/monitoring/prometheus/prometheus.yml" >/dev/null

echo "==> 유닛 설치"
for name in prometheus grafana; do
  unit="weatherchat-$name.service"
  sed -e "s#__REPO__#$REPO#g" -e "s#__USER__#$RUN_USER#g" \
      -e "s#__PROM__#$PROM#g" -e "s#__GRAFANA__#$GRAF#g" \
      "$HERE/$unit" > "/etc/systemd/system/$unit"
done
systemctl daemon-reload
for name in prometheus grafana; do
  systemd-analyze verify "/etc/systemd/system/weatherchat-$name.service"
done
systemctl enable weatherchat-prometheus.service weatherchat-grafana.service
systemctl restart weatherchat-prometheus.service weatherchat-grafana.service

echo "==> 상태 (Grafana 첫 기동은 20초쯤 걸린다)"
for _ in $(seq 1 45); do curl -s -m2 http://127.0.0.1:3000/api/health >/dev/null && break; sleep 1; done
for name in prometheus grafana; do
  printf 'weatherchat-%s: %s / %s\n' "$name" \
    "$(systemctl is-enabled "weatherchat-$name" 2>/dev/null || true)" \
    "$(systemctl is-active "weatherchat-$name" 2>/dev/null || true)"
done
curl -s -m3 http://127.0.0.1:9090/-/ready || echo "(Prometheus 응답 없음 — journalctl -u weatherchat-prometheus -n 50)"
echo
curl -s -m3 -o /dev/null -w 'Grafana /api/health: %{http_code}\n' http://127.0.0.1:3000/api/health || true
echo "로그: journalctl -u weatherchat-prometheus -u weatherchat-grafana -f"
