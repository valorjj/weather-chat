# 16. 운영 전환 계획 — Mac 한 대 → 모델 서버 PC(WSL) (ADR-192~195)

> 상태: **2026-12-18 01:33~01:38 KST 전환 완료**(사용자 승인). 준비·전환 기록은 `03-progress.md`의 '운영 이전 준비 1~3'·'운영 전환'. 8절 '전환 뒤 할 일'이 남아 있다.
> 이 문서에는 주소·호스트·토큰 값을 쓰지 않는다. `<WSL_USER>@<모델서버-호스트>`는 Mac 세션이 아는 값으로 바꿔 쓴다.

## 0. 역할과 전제

| 누가 | 하는 일 |
|---|---|
| 운영자(사용자) | 승인, sudo 비밀번호(WSL·Mac), Cloudflare 대시보드에서 토큰 복사(ADR-194) |
| Mac 세션 | Mac 운영 중지(launchd), DB·닉네임 비밀값 백업·전송, Mac cloudflared 중지 |
| WSL 세션 | 받은 파일 검사·배치, WSL 서비스 시작, 확인, 기록 |

이미 끝난 것(전환 전 다시 확인만):

- WSL: `weatherchat-redis` enabled/active, `weatherchat-{app,worker,tunnel}` 설치만(disabled), `client/dist` 빌드, `.env` 두 개(600), `server/data/`는 비어 있음.
- vLLM은 이 PC tailnet IP에서 응답(ADR-193). 리허설(빈 DB, 8131)에서 입장·제보·vLLM 정리 통과.
- Mac과 WSL이 **같은 커밋**인지: 양쪽에서 `git rev-parse --short HEAD`가 같아야 한다(WSL 쪽 이번 준비 커밋이 Mac에 반영돼 있지 않으면 Mac은 이전 커밋이어도 된다. 앱 코드는 같아야 한다 — `git diff <Mac커밋> HEAD -- server client`가 비어 있는지 확인).

옮기는 운영 데이터는 두 개뿐이다.

| 파일 | 뜻 | 없으면 |
|---|---|---|
| `server/data/weather_chat.db` (WAL) | 제보·건의함·수집첩·쪽지 | 데이터 전부 없음 |
| `server/data/nickname_tag_secret` | 닉네임 태그(#xxxx) 계산 비밀값 | 새로 만들어져 같은 사람의 태그가 바뀜 |

Redis(메모리 전용, `save ""`)는 옮기지 않는다. 최근 1시간 소품 집계·쿨다운·기상청 캐시는 Mac 재시작 때처럼 비고, 다시 쌓인다.

## 1. 직전 점검 (전환 시작 전, 중단 없음)

WSL:

```bash
cd ~/weather-chat && git status --short && git rev-parse --short HEAD
systemctl is-active vllm weatherchat-redis          # active active
ls -A server/data                                    # 비어 있어야 함
curl -s -m3 -o /dev/null -w '%{http_code}\n' "$(grep ^WC_VLLM_BASE_URL= server/.env | cut -d= -f2-)/models"   # 200
```

운영자: 토큰 파일 저장(ADR-194). 대시보드 Zero Trust → Networks → Tunnels → (운영 터널) → Configure → 설치 명령에서 `eyJ`로 시작하는 토큰 부분만 복사한 뒤 WSL 터미널에서:

```bash
sudo install -d -m 700 /etc/cloudflared
read -rs -p '터널 토큰 붙여넣기: ' T; echo
printf '%s' "$T" | sudo sh -c 'umask 077; cat > /etc/cloudflared/tunnel-token'; unset T
sudo stat -c '%a %U %s' /etc/cloudflared/tunnel-token    # 600 root (길이 수백)
sudo head -c 3 /etc/cloudflared/tunnel-token; echo       # eyJ
```

토큰 파일만 미리 두고 **터널은 켜지 않는다**(켜는 순간 Mac 커넥터와 요청을 나눠 받는다).

## 2. Mac 운영 중지 (중단 시작) — Mac 세션

새 제보를 먼저 막고, 큐를 비운 뒤 워커를 내린다. `bootout`만 하면 다음 로그인 때 다시 뜨므로 `disable`도 한다(DB 분기 방지).

```bash
D=gui/$(id -u)
launchctl bootout $D/com.weatherchat.app && launchctl disable $D/com.weatherchat.app
# 처리 대기 제보가 0이 될 때까지(보통 즉시, 최대 수십 초)
until [ "$(redis-cli XLEN wc:jobs:report)" = 0 ]; do sleep 2; done
launchctl bootout $D/com.weatherchat.worker && launchctl disable $D/com.weatherchat.worker
launchctl bootout $D/com.weatherchat.redis  && launchctl disable $D/com.weatherchat.redis
lsof -iTCP:8080 -sTCP:LISTEN || echo "8080 닫힘"
```

이 시점부터 방문자는 Cloudflare 502를 본다(Mac cloudflared는 아직 붙어 있음). 외부 가동 확인 서비스 알림이 올 수 있다.

## 3. Mac에서 DB 백업·전송 — Mac 세션

앱·워커가 모두 내려간 뒤 backup API로 한 파일로 만들고(WAL 반영), 무결성을 본 뒤 보낸다. 값은 출력하지 않는다.

```bash
cd <Mac 저장소>/server/data && ls -la            # 다른 운영 파일이 있으면 멈추고 WSL 세션에 알린다
B=~/weather-chat-cutover && mkdir -p $B && chmod 700 $B
python3 - weather_chat.db $B/weather_chat.db <<'PY'
import sqlite3, sys
s = sqlite3.connect(sys.argv[1]); d = sqlite3.connect(sys.argv[2]); s.backup(d)
print("integrity:", d.execute("PRAGMA integrity_check").fetchone()[0])
print("reports:", d.execute("select count(*) from reports").fetchone()[0])
d.close(); s.close()
PY
cp -p nickname_tag_secret $B/ && chmod 600 $B/*
shasum -a 256 $B/weather_chat.db $B/nickname_tag_secret | awk '{print $1}'   # 해시만 기록(값 아님)
for f in weather_chat.db nickname_tag_secret; do
  tailscale ssh <WSL_USER>@<모델서버-호스트> "umask 077; mkdir -p ~/cutover-in; cat > ~/cutover-in/$f" < $B/$f
done
```

Mac의 원본 `server/data/`는 롤백용으로 그대로 둔다.

## 4. WSL에 DB 배치 — WSL 세션

```bash
cd ~/weather-chat
sha256sum ~/cutover-in/* | awk '{print $1}'      # Mac 해시와 같아야 함
python3 - ~/cutover-in/weather_chat.db <<'PY'
import sqlite3, sys
d = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
print("integrity:", d.execute("PRAGMA integrity_check").fetchone()[0])
print("reports:", d.execute("select count(*) from reports").fetchone()[0])
PY
wc -c < ~/cutover-in/nickname_tag_secret         # 길이만
install -d -m 700 server/data
install -m 600 ~/cutover-in/weather_chat.db ~/cutover-in/nickname_tag_secret server/data/
```

## 5. WSL 서비스 시작 — 운영자(sudo)

```bash
cd ~/weather-chat && sudo infra/systemd/install.sh --start
```

`weatherchat-app`·`weatherchat-worker` enabled/active, health `{"status":"ok","llm_provider":"vllm","llm":"ok"}`가 나와야 한다. 아니면 `journalctl -u weatherchat-app -u weatherchat-worker -n 80`을 보고, 고칠 수 없으면 9절 롤백.

## 6. cloudflared 시작 — 운영자(sudo)

```bash
sudo systemctl enable --now weatherchat-tunnel
journalctl -u weatherchat-tunnel -n 30 --no-pager | grep -i 'Registered tunnel connection'   # 보통 4줄
```

대시보드 터널 화면에 커넥터가 둘(Mac·WSL)로 보인다. 이때부터 요청이 둘로 나뉘어 일부는 여전히 502(Mac 쪽)다 → 7·8을 바로 이어서 한다.

## 7. health와 사이트 확인 — WSL 세션

```bash
curl -s http://127.0.0.1:8080/api/health
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w '%{http_code} ' https://weather.markflowing.com/api/health; done; echo
```

- 공개 주소에서 200이 섞여 나오면 WSL 커넥터가 일하는 것이다(502가 섞이는 건 Mac 커넥터 — 8에서 사라진다).
- 브라우저 확인은 운영자가 한다: 메인·`/about`이 뜨는지, 광장 접속 표시가 정상인지. 확인용 제보·채팅은 하지 않는다.

## 8. Mac cloudflared 중지 (중단 끝) — Mac 세션 + 운영자(Mac sudo)

롤백할 수 있게 지우지 않고 멈춘 뒤 자동 시작만 끈다.

```bash
sudo launchctl bootout system/com.cloudflare.cloudflared
sudo launchctl disable system/com.cloudflare.cloudflared
```

WSL에서 공개 health를 다시 6번 불러 **모두 200**이면 전환 완료. 대시보드 커넥터가 하나(WSL)인지 운영자가 확인한다. Mac에서 `sudo cloudflared service uninstall`과 `infra/launchd/uninstall.sh`로 정리한다(1주일 보관 예정이었으나 12-18에 바로 정리 — 이후 롤백은 WSL 백업으로만).

전환 뒤 할 일(중단 없음):

- 모니터링 이전(ADR-195): WSL에 Prometheus·Grafana 설치(systemd, 127.0.0.1 전용), 대상은 `127.0.0.1:9108`·`:9109`와 vLLM(`gen-targets.sh`). Mac 모니터링 컨테이너는 설치 확인 뒤 중지.
- 배포는 이제 WSL에서 `infra/systemd/redeploy.sh`(DB 백업 포함). Mac의 `infra/launchd/redeploy.sh`는 쓰지 않는다.
- 03-progress에 전환 시각·실제 중단 시간·health 결과 기록, 08 문서 '공개 주소 502' 행을 WSL 기준으로 고친다.
- 재부팅 복구 테스트(08 문서 9-6과 같은 방식): Windows 재시작 뒤 vllm·앱·워커·터널이 모두 스스로 뜨는지.

## 9. 롤백

**언제:** 5에서 앱이 뜨지 않음, 6에서 터널이 등록되지 않음, 7에서 공개 health가 200을 못 받음, 전환 뒤 치명적 오류.

**원칙:** 운영 DB는 한쪽에서만 쓴다. WSL 앱이 한 번이라도 떠서 요청을 받았다면 WSL DB가 최신이므로 Mac으로 되돌려 보낸다.

1. WSL(운영자): `sudo systemctl disable --now weatherchat-tunnel weatherchat-app weatherchat-worker`
2. WSL 앱이 요청을 받았다면(WSL 세션): 3절과 같은 backup API로 `server/data/weather_chat.db`를 한 파일로 만들어 Mac으로 보내고, Mac 세션이 Mac `server/data/weather_chat.db`를 그 파일로 바꾼다(기존 `-wal`·`-shm`은 지운다). 받지 않았다면 건너뛴다(Mac 원본 그대로).
3. Mac(Mac 세션):
   ```bash
   D=gui/$(id -u)
   for n in redis app worker; do launchctl enable $D/com.weatherchat.$n; launchctl bootstrap $D ~/Library/LaunchAgents/com.weatherchat.$n.plist; done
   curl -s http://127.0.0.1:8080/api/health
   ```
4. Mac cloudflared를 이미 내렸다면(운영자, Mac sudo): `sudo launchctl enable system/com.cloudflare.cloudflared && sudo launchctl bootstrap system /Library/LaunchDaemons/com.cloudflare.cloudflared.plist`
5. 공개 health 200 확인 → 원인을 03-progress에 기록하고 다시 계획.

## 10. 예상 중단 시간

| 구간 | 예상 |
|---|---|
| 2 Mac 앱 중지·큐 비우기 | 1분 |
| 3 백업·전송(DB 1MB 미만) | 1~2분 |
| 4 검사·배치 | 1분 |
| 5 WSL 서비스 시작·health | 1분 |
| 6 터널 등록 | 1분 이내 |
| 7·8 확인·Mac 터널 중지(이 사이 일부 요청 502) | 2~3분 |
| **합계** | **약 7~10분**(완전 중단 약 5분 + 간헐 502 약 3분) |

방문이 적은 시간대(이른 아침 등)에 하고, 롤백까지 가면 10~15분을 더 본다.
