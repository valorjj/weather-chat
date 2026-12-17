#!/bin/bash
# 운영 배포 갱신 — 모델 서버 PC(WSL) (ADR-192). Mac 의 infra/launchd/redeploy.sh 대응.
# 사용(일반 사용자로, 사용자 승인 후): infra/systemd/redeploy.sh
#   DB 백업 → git pull → uv sync → npm ci·build → 앱·워커 재시작(sudo) → health 확인
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"
DB="$REPO/server/data/weather_chat.db"
BACKUPS="$REPO/server/data/backups"
KEEP=14

cd "$REPO"
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "추적 파일에 커밋 안 된 변경이 있습니다. 정리 후 다시 실행하세요."; exit 1; }

# 1) DB 백업(WAL 이라 파일 복사 대신 SQLite backup API, 최근 $KEEP 개만 남긴다)
if [ -f "$DB" ]; then
  mkdir -p "$BACKUPS"
  out="$BACKUPS/weather_chat.$(date +%Y%m%d-%H%M%S).db"
  python3 - "$DB" "$out" <<'PY'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
dst.close(); src.close()
if ok != "ok":
    sys.exit(f"백업 무결성 검사 실패: {ok}")
PY
  echo "DB 백업: $out"
  ls -1t "$BACKUPS"/weather_chat.*.db | tail -n +$((KEEP + 1)) | xargs -r rm -f
fi

# 2) 코드·의존성·클라이언트
git pull --ff-only
(cd server && uv sync --frozen)
npm --prefix client ci
npm --prefix client run build   # 운영 앱이 client/dist 를 직접 서빙한다 = 곧 운영 반영

# 3) 재시작(워커는 SIGTERM 으로 진행 중 제보를 마치고 내려간다, ADR-175)
sudo systemctl restart weatherchat-app.service weatherchat-worker.service
sleep 4
systemctl is-active weatherchat-app.service weatherchat-worker.service
curl -s --max-time 5 http://127.0.0.1:8080/api/health || { echo "헬스체크 실패 — journalctl -u weatherchat-app -n 50"; exit 1; }
echo
