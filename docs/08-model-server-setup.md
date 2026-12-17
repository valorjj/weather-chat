# 08. 모델 서버 연결 체크리스트 (Mac mini ↔ Windows vLLM)

> 목적: 오늘 밤 Mac mini를 Windows PC 옆에 두고 **Tailscale → WSL2 vLLM → 모델 → Mac 호출 → 공개 실행**까지 한 번에 끝낸다.
> 원칙: vLLM 8000 포트는 **Tailscale 안에서만** 접근 가능해야 한다. Cloudflare Tunnel에 절대 연결하지 않는다(ADR-024). 토큰·키 값은 저장소·문서·채팅에 남기지 않는다.

진행하면서 각 단계의 `[ ]`를 `[x]`로 바꾸고, 막히면 오류 메시지 그대로 가져오면 된다.

---

## 0. 준비물 확인 (5분)

- [ ] Windows: NVIDIA 드라이버 최신. PowerShell에서 `nvidia-smi` → RTX 4060 Ti, 8188MiB 표시
- [ ] Windows 디스크 여유 30GB 이상(WSL 배포판 + 모델 캐시)
- [ ] Mac mini: 모델 서버와 같은 망에서 터널 재연결 확인 — `curl -s -o /dev/null -w "%{http_code}\n" https://weather.markflowing.com/api/health` (앱 서버가 꺼져 있으면 502, 터널 자체가 죽었으면 530/1033)

## 1. Tailscale (15분)

권장 구성(A): **Tailscale을 WSL2 안에 설치**한다. vLLM이 WSL2의 tailnet IP에 직접 바인딩되므로 Windows 방화벽·포트 프록시·mirrored 네트워킹을 건드릴 필요가 없다.

- [ ] Mac mini: Tailscale 앱 설치 → 로그인 → `tailscale ip -4` 로 100.x 주소 확인
- [ ] WSL2(2단계 후): `curl -fsSL https://tailscale.com/install.sh | sh` → `sudo tailscale up` → 브라우저 로그인 → `tailscale ip -4` (이 값이 `<WSL_TS_IP>`)
- [ ] WSL 재시작 후에도 붙도록: `sudo systemctl enable --now tailscaled` (WSL systemd 필요 — 2단계)
- [ ] Mac에서 `tailscale ping <WSL_TS_IP>` → pong
- [ ] (선택) 관리 콘솔에서 기기 이름을 `mac-mini`, `win-vllm`처럼 바꿔 두기

> 대안(B): Windows에 Tailscale을 설치하고 `.wslconfig`에 `networkingMode=mirrored`를 쓰는 방법. 이 경우 Windows Defender 방화벽 + Hyper-V 방화벽 둘 다 8000 인바운드를 **Tailscale 대역(100.64.0.0/10)으로만** 열어야 해서 단계가 많다. A가 막힐 때만 쓴다.

## 2. WSL2 + CUDA (20분)

- [ ] PowerShell(관리자): `wsl --install -d Ubuntu-24.04` → 재부팅 → 사용자 생성
- [ ] `wsl --update` 후 WSL 안에서 `nvidia-smi` 가 GPU를 보여야 함
  - **WSL 안에는 NVIDIA 리눅스 드라이버를 설치하지 않는다**(Windows 드라이버가 전달됨)
- [ ] systemd 켜기: `/etc/wsl.conf`
  ```ini
  [boot]
  systemd=true
  ```
  PowerShell에서 `wsl --shutdown` 후 다시 진입
- [ ] (권장) `%UserProfile%\.wslconfig` — 메모리 상한(모델 로딩 시 RAM 사용)
  ```ini
  [wsl2]
  memory=16GB
  ```
- [ ] 기본 도구: `sudo apt update && sudo apt install -y build-essential curl git python3.12-dev` (**python3.12-dev 필수** — 없으면 vLLM 첫 기동 때 Triton이 `Python.h: No such file` 로 실패)
- [ ] uv 설치: `curl -LsSf https://astral.sh/uv/install.sh | sh`

## 3. vLLM 설치 (15분)

```bash
mkdir -p ~/vllm && cd ~/vllm
uv venv --python 3.12
source .venv/bin/activate
uv pip install vllm
python -c "import vllm, torch; print(vllm.__version__, torch.cuda.is_available())"   # True 여야 함
```

- [ ] 버전과 `True` 확인 → 버전 번호를 `docs/03-progress.md`에 기록

## 4. 모델 선택 + 기동 (20분)

8GB 중 Windows 화면 출력이 약 1.2GB를 쓴다(실측 1245MiB). vLLM은 기동 시 `utilization × 8188MiB`만큼 빈 메모리를 요구하므로 0.85(≈6.96GB)는 실패할 수 있다 → `--gpu-memory-utilization 0.8`에서 시작한다. 제보 한 건은 입력이 짧고(프롬프트+스키마 ≈ 1.5k 토큰) 출력 `max_tokens=400`이므로 `--max-model-len 4096`이면 충분하다.

| 순위 | 모델 | 가중치(대략) | 장점 | 주의 |
|---|---|---|---|---|
| **1 (시작점)** | `Qwen/Qwen3-4B-Instruct-2507-FP8` | ~4.5GB | Qwen 공식 양자화, Apache-2.0, 비추론(thinking 없음) 모델이라 400토큰 안에 JSON이 끝남, 4060 Ti(Ada)는 FP8 지원 | 한국어는 준수하지만 EXAONE보다 어색할 수 있음 |
| 2 | `LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct-AWQ` | ~2GB | LG 공식, 한국어 특화, 가장 여유로움 | **비상업 라이선스** — 토이 범위에서만. 작은 모델이라 분류 정확도 확인 필요 |
| 3 (여유 있으면) | `LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct-AWQ` | ~5.5GB | 한국어 품질 최상 후보 | 화면 출력 1.2GB를 빼면 빈 메모리 ≈6.9GB라 사실상 불가에 가까움 — 시도한다면 `--max-model-len 2048`, `--gpu-memory-utilization 0.82`, `--enforce-eager`. 비상업 라이선스 |

> 제외: Qwen3-8B 등 하이브리드 추론 모델은 기본으로 `<think>`를 출력해 토큰을 소모한다. 현재 `VllmProvider`는 `chat_template_kwargs`를 보내지 않으므로 쓰려면 코드 변경이 먼저 필요하다.
> 크기·적합성은 커뮤니티 자료 기준 추정치다. 실제 VRAM은 기동 로그와 `nvidia-smi`로 확인한다.

기동 명령(1순위 예시, `<WSL_TS_IP>`는 1단계 값):

```bash
cd ~/vllm && source .venv/bin/activate
vllm serve Qwen/Qwen3-4B-Instruct-2507-FP8 \
  --host <WSL_TS_IP> --port 8000 \
  --served-model-name weather-harness \
  --max-model-len 4096 \
  --gpu-memory-utilization 0.8 \
  --max-num-seqs 8
```

- [ ] 로그에 `Application startup complete` → 다른 WSL 창에서 `nvidia-smi`로 VRAM 사용량 기록
- [ ] OOM이면: `--gpu-memory-utilization 0.75` → `--max-model-len 2048` → `--enforce-eager` 순으로 하나씩
- [ ] `--host`를 tailnet IP로 두면 LAN·인터넷에는 열리지 않는다. `0.0.0.0` 쓰지 않기
- [ ] `--served-model-name`을 고정해 두면 모델을 바꿔도 Mac 쪽 `WC_VLLM_MODEL`은 그대로 둘 수 있다
- [ ] **`--api-key`는 오늘은 쓰지 않는다.** 현재 `VllmProvider`가 Authorization 헤더를 보내지 않는다. 접근 통제는 Tailscale이 담당하고, 키가 필요해지면 `WC_VLLM_API_KEY` 설정 추가를 별도 태스크로 만든다

## 5. Mac에서 호출 확인 (15분)

- [ ] 연결: `curl -s http://<WSL_TS_IP>:8000/v1/models` → `weather-harness` 보임
- [ ] 프로브 스크립트:
  ```bash
  cd server
  uv run python scripts/vllm_probe.py --base-url http://<WSL_TS_IP>:8000/v1 --model weather-harness
  ```
  - 종료 코드 0 = 통과, 1 = 폴백률 20% 초과(프롬프트/모델 문제), 2 = 연결 실패(1·4단계 재확인)
  - 결과 파일 `server/data/probe-*.json`(gitignore) — p50/p95 지연, 폴백률, 원시 스키마 유효율을 `docs/03-progress.md`에 옮겨 적기
- [ ] 2·3순위 모델도 시험했다면 같은 지표로 비교 → 최종 모델은 사용자가 결정해 ADR로 기록

## 6. 앱을 vLLM으로 전환 (5분)

`server/.env` (커밋 금지, `.gitignore`에 이미 포함):

```dotenv
WC_LLM_PROVIDER=vllm
WC_VLLM_BASE_URL=http://<WSL_TS_IP>:8000/v1
WC_VLLM_MODEL=weather-harness
WC_VLLM_TIMEOUT_SECONDS=8
```

- [ ] 프로브 p95가 8초에 가까우면 타임아웃을 늘리기보다 더 작은 모델을 먼저 검토(시간 초과 = 폴백 카드)

## 7. 공개 실행 (10분)

T9(단일 출처 정적 서빙) 반영 후 기준. 정확한 명령은 README "공개 실행" 절을 따른다.

```bash
cd client && npm run build
redis-server infra/redis.conf          # 다른 터미널, 이미 떠 있으면 생략
cd server && uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

- [ ] `https://weather.markflowing.com/` 접속 → 입장 → 제보 1건 → 카드 결과가 Mock이 아닌 실제 모델 결과인지 확인
- [ ] 휴대폰(LTE)으로도 접속해 외부망 확인
- [ ] 앱 서버 상시 실행 여부는 아직 미결정 — 오늘은 터미널 수동 실행으로 충분

## 8. 끝나고 기록

- [ ] `docs/03-progress.md`: vLLM 버전, 모델, VRAM 사용량, 프로브 결과 요약, 남은 문제
- [ ] 결정이 생겼다면(최종 모델 등) `docs/04-decisions.md`에 ADR 추가

## 9. 재부팅·정전 뒤 vLLM 자동 복구 (약 40분, 모델 서버 PC 앞에서)

> 배경(2026-12-10): WSL 안의 Tailscale(`<모델서버-호스트>`)이 새벽 03:29 KST 이후 끊겼고, 아침에 Windows 화면은 켜져 있었다. vLLM을 터미널에서 손으로 `vllm serve`로 띄우는 방식이라, Windows 재부팅(업데이트)·WSL 종료·정전 중 무엇이든 한 번 일어나면 다시 뜨지 않는다. 아래 9-1로 원인을 확인하고 9-2~9-5로 자동 복구를 만든다. `<WSL_USER>`는 WSL 사용자 이름, 배포판 이름은 `wsl -l -v`로 확인(예: `Ubuntu-24.04`).

### 9-1. 원인 확인 (5분, PowerShell)

```powershell
Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,1074,6006,6008; StartTime=(Get-Date).AddDays(-2)} |
  Format-List TimeCreated, Id, ProviderName, Message
```

| 03:2x 무렵 보이는 이벤트 | 뜻 | 대응 |
|---|---|---|
| 1074 (`TrustedInstaller`·`wuauserv`·`MoUsoCoreWorker` 언급) | Windows 업데이트 재시작 | 9-2~9-4로 충분, 9-5 업데이트 설정 |
| 41(Kernel-Power) + 6008 | 갑자기 전원이 끊김(전원 버튼·멀티탭·정전·고양이) | 9-2~9-4 + 9-5 BIOS 'AC 복구 시 켜기' |
| 재시작 이벤트 없음 | Windows는 그대로고 WSL만 꺼짐 | 9-2~9-4(특히 9-4 WSL 유지) |

결과를 `docs/03-progress.md`에 한 줄 남긴다.

### 9-2. Tailscale을 WSL 시작 때 자동으로 (2분, WSL)

```bash
sudo systemctl enable --now tailscaled
tailscale status    # <모델서버-호스트> 가 보이면 OK
```

### 9-3. vLLM을 systemd 서비스로 (15분, WSL)

먼저 손으로 띄운 vLLM이 있으면 Ctrl+C로 끈다(GPU 메모리를 두 번 잡지 않게).

`sudo nano /etc/systemd/system/vllm.service`:

```ini
[Unit]
Description=vLLM weather-harness
After=network-online.target tailscaled.service
Wants=network-online.target tailscaled.service
# 재시작 횟수 제한 없음(GPU가 돌아올 때까지 계속 시도, ADR-177)
StartLimitIntervalSec=0

[Service]
User=<WSL_USER>
WorkingDirectory=/home/<WSL_USER>/vllm
# 부팅 직후엔 tailnet IP가 늦게 잡힐 수 있어 최대 2분 기다린다
ExecStartPre=/bin/bash -c 'for i in $(seq 1 60); do tailscale ip -4 >/dev/null 2>&1 && exit 0; sleep 2; done; exit 1'
ExecStart=/bin/bash -c 'exec /home/<WSL_USER>/vllm/.venv/bin/vllm serve Qwen/Qwen3-4B-Instruct-2507-FP8 --host "$(tailscale ip -4 | head -1)" --port 8000 --served-model-name weather-harness --max-model-len 4096 --gpu-memory-utilization 0.8 --max-num-seqs 8'
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now vllm
journalctl -u vllm -f        # 'Application startup complete' 가 나오면 Ctrl+C
```

- 옵션은 4절 기동 명령과 같다(모델을 바꾸면 여기도 같이). `--host`는 계속 tailnet IP만(0.0.0.0 금지).
- `Restart=always`라 vLLM이 어떤 식으로 끝나도(정상 종료 포함) 15초 뒤 다시 뜬다. `on-failure`였을 때 엔진이 죽고 vLLM이 종료 코드 0으로 끝나 재시작되지 않은 사고가 있었다(2026-12-15, ADR-177). `sudo systemctl stop vllm`으로 끈 것은 다시 띄우지 않는다.

### 9-4. Windows가 켜지면 WSL도 켜지고 계속 살아 있게 (10분, Windows)

WSL은 누군가 부르기 전까지 시작하지 않고, 열린 창이 없으면 잠시 뒤 스스로 꺼질 수 있다. 작업 스케줄러로 '켜 두는 프로세스'를 하나 띄운다.

1. `%UserProfile%\.wslconfig`의 `[wsl2]`에 한 줄 추가(빈 시간에 VM이 꺼지지 않게):
   ```ini
   vmIdleTimeout=-1
   ```
2. 작업 스케줄러 → 작업 만들기
   - 일반: 이름 `WSL-keepalive`, **'사용자의 로그온 여부에 관계없이 실행'**, '가장 높은 수준의 권한으로 실행'
   - 트리거: **'시작할 때'**(로그인 안 해도 실행)
   - 동작: 프로그램 `wsl.exe`, 인수 `-d Ubuntu-24.04 --exec sleep infinity`
   - 설정: '작업이 실패하면 다시 시작' 1분 간격 3회, **'다음 시간 이상 실행되면 작업 중지' 체크 해제**
   - 조건: '컴퓨터의 AC 전원이 켜져 있는 경우에만' 해제해도 무방(데스크톱)
3. PowerShell에서 `wsl --shutdown` → 작업 스케줄러에서 `WSL-keepalive` 마우스 오른쪽 '실행' → 1~2분 뒤 Mac에서 9-6 확인.

> '로그온 여부에 관계없이'로 WSL이 안 뜨는 환경이면 대안: Windows 자동 로그인(`netplwiz`) + 트리거를 '로그온할 때'로.

### 9-5. 꺼질 일 자체를 줄이기 (5분)

- **드라이버 자동 설치 끄기(ADR-177):** Windows Update가 NVIDIA 드라이버를 몰래 바꾸면 WSL이 GPU를 잃고(`nvidia-smi`: `libnvidia-ml.so` 없음) vLLM 엔진이 죽는다. `Win+R` → `sysdm.cpl` → 하드웨어 → **장치 설치 설정 → '아니요'**. Pro 이상이면 `gpedit.msc` → 컴퓨터 구성 → 관리 템플릿 → Windows 구성 요소 → Windows 업데이트 → (업데이트 관리) → **'Windows 업데이트에 드라이버 포함 안 함' = 사용**도 함께. 드라이버는 직접 NVIDIA 사이트에서 받아 올리고, 올린 뒤 `wsl --shutdown` → Ubuntu 터미널 열기 → `nvidia-smi` 확인.
- **GPU를 잃었을 때 복구:** PowerShell `wsl --shutdown` → Ubuntu 터미널 열기 → `nvidia-smi` → 보이면 `sudo systemctl restart vllm`. 그래도 안 보이면 드라이버 설치가 재부팅을 기다리는 중이니 Windows 재부팅.

- 설정 → Windows 업데이트 → 고급 옵션: **'업데이트를 마치기 위해 최대한 빨리 다시 시작' 끄기**, 사용 시간(활성 시간)을 넓게. Home 에디션은 재시작을 완전히 막을 수 없으므로 9-2~9-4가 본 대책이다.
- 전원: 절전 '안 함', 최대 절전 끄기(이미 설정했다면 그대로).
- (정전·전원 끊김 대비) BIOS/UEFI의 **'Restore on AC Power Loss' → Power On**(메인보드마다 이름 다름). 전원이 돌아오면 PC가 스스로 켜지고 9-4가 이어받는다.
- 고양이 대비: 멀티탭 스위치 덮개 또는 스위치 없는 멀티탭.

### 9-6. 재부팅 복구 테스트 (10분)

1. PowerShell: `Restart-Computer` (로그인하지 말고 그대로 둔다)
2. 3~5분 뒤 Mac에서:
   ```bash
   tailscale status | grep <모델서버-호스트>         # online
   curl -s https://weather.markflowing.com/api/health   # "llm":"ok" (최대 30초 캐시)
   ```
3. `"llm":"ok"`면 성공 → `docs/03-progress.md`의 '재부팅 복구 테스트' 항목을 완료로 기록(걸린 시간 포함). 실패하면 WSL에서 `systemctl status vllm tailscaled`, `journalctl -u vllm -b`.

## 10. 밖에서 상태 보고 고치기 (약 20분, 모델 서버 PC 앞에서 한 번)

> 배경(2026-12-17, ADR-191): vLLM이 낮에 꺼졌는데 운영자가 밖에 있어 반나절 넘게 복구하지 못했다. Windows 11 Home은 원격 데스크톱(RDP)으로 접속을 받을 수 없어서 아래 두 가지를 쓴다.

### 10-1. Tailscale SSH (WSL 터미널, 평소 진단·복구용)

- [ ] WSL에서 `sudo tailscale up --ssh` (기존 로그인 그대로, 비밀번호·키를 따로 만들지 않는다)
- [ ] Tailscale 관리 화면의 Access controls에 ssh 규칙이 내 계정→내 기기로 허용돼 있는지 확인(기본 정책이면 허용)
- [ ] Mac에서 `tailscale ssh <WSL_USER>@<모델서버-호스트>` → 접속되면 `systemctl status vllm --no-pager`
- 이걸로 `systemctl`·`journalctl`·`nvidia-smi`·`sudo systemctl restart vllm`을 밖에서 할 수 있다. WSL이 꺼졌거나 Windows 재부팅이 필요하면 10-2를 쓴다.

### 10-2. Chrome 원격 데스크톱 (Windows 화면 전체, 비상용)

- [ ] Windows Chrome에서 원격 데스크톱 페이지 → '원격 액세스 설정' → 호스트 설치 → 기기 이름과 PIN(6자리 이상) 설정
- [ ] Windows 전원 설정에서 '절전 모드 = 안 함' (잠들면 접속이 안 된다)
- [ ] Mac 브라우저에서 같은 계정으로 접속 테스트 → PowerShell에서 `wsl -l -v` 확인
- PIN 입력과 화면 조작은 운영자가 직접 한다.

### 10-3. 같이 확인할 것 (9절 적용 여부)

- [ ] `systemctl is-enabled vllm` → `enabled`, `systemctl cat vllm`에 `Restart=always`·`RestartSec=15`
- [ ] vLLM을 터미널에서 손으로 띄운 것이 남아 있지 않은지(`ps aux | grep "vllm serve"`가 서비스 하나만)
- [ ] `systemctl is-enabled tailscaled` → `enabled`, 작업 스케줄러에 `WSL-keepalive`
- [ ] 이번 꺼짐 원인: `journalctl -u vllm --since "2026-12-16 16:30" --no-pager | head -80`, `nvidia-smi`

## 문제가 생기면

| 증상 | 먼저 볼 곳 |
|---|---|
| WSL에서 `nvidia-smi` 없음 | Windows 드라이버 재설치, `wsl --update`, WSL 안에 리눅스 드라이버를 깔지 않았는지 |
| `torch.cuda.is_available()` False | vLLM이 CUDA 휠로 설치됐는지, WSL 재시작 |
| vLLM 기동 중 OOM | 4단계 OOM 순서, Windows에서 GPU 쓰는 앱(브라우저 하드웨어 가속, 게임) 종료 |
| Mac → 8000 연결 거부 | vLLM `--host`가 tailnet IP인지, `tailscale status`에서 두 기기 online인지 |
| Mac → 타임아웃 | WSL이 내려갔는지(창을 닫으면 종료될 수 있음), `tailscale ping`. 재부팅·정전 뒤라면 9절 자동 복구 |
| 응답은 오는데 폴백만 나옴 | 프로브의 원시 스키마 유효율 → 낮으면 모델 문제, 높은데 폴백이면 후처리·검증 로그 |
| 공개 주소 502 | (2026-12-18 이후 운영은 모델 서버 PC WSL, ADR-192) `systemctl status weatherchat-app weatherchat-tunnel`, `curl -s 127.0.0.1:8080/api/health`, `journalctl -u weatherchat-app -n 80` |
