#!/usr/bin/env bash
# server/.env(또는 루트 .env)의 WC_VLLM_BASE_URL 에서 vLLM /metrics 수집 대상을 만들어
# targets/vllm.json(gitignore)에 쓰고, Grafana 비밀번호 파일(.env)이 없으면 만든다.
# 주소·비밀번호 값은 출력하지 않는다.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p targets
ROOT=../..

python3 - "$ROOT/.env" "$ROOT/server/.env" <<'PY'
import json, sys
from urllib.parse import urlparse

url = ""
for path in sys.argv[1:]:  # 뒤 파일이 우선(앱 설정과 같은 규칙)
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line.startswith("WC_VLLM_BASE_URL="):
                url = line.split("=", 1)[1].strip().strip("\"'")
    except FileNotFoundError:
        pass
netloc = urlparse(url).netloc
targets = [{"targets": [netloc], "labels": {"job": "vllm"}}] if netloc else []
json.dump(targets, open("targets/vllm.json", "w"))
print("vllm target:", "생성됨" if netloc else "WC_VLLM_BASE_URL 없음 — 비어 있음")
PY

if [ ! -f .env ]; then
  umask 077
  printf 'GF_SECURITY_ADMIN_PASSWORD=%s\n' "$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')" > .env
  echo "Grafana 비밀번호 파일(.env) 새로 만듦"
fi
