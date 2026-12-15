"""설정값 (docs/02-architecture.md §5.4). 환경변수 `WC_` 접두사, `server/.env` 로드."""

from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="WC_",
        # 루트 .env 에 기상청 키가 있다(ADR-050). 뒤의 server/.env 가 우선.
        env_file=(SERVER_DIR.parent / ".env", SERVER_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    LLM_PROVIDER: Literal["mock", "vllm"] = "mock"
    VLLM_BASE_URL: str = "http://127.0.0.1:8000/v1"
    VLLM_MODEL: str = ""
    VLLM_TIMEOUT_SECONDS: float = 8
    VLLM_MAX_CONCURRENCY: int = 8  # vLLM --max-num-seqs 와 같게 (ADR-036)
    VLLM_MAX_QUEUE: int = 16  # 초과 대기는 즉시 폴백
    METRICS_PORT: int = 9108  # Prometheus 지표 전용 포트(공개 8080과 별개, 0 이면 끔, ADR-173)
    METRICS_HOST: str = "127.0.0.1"  # 공개 인터페이스(0.0.0.0·Tailscale IP) 금지
    WORKER_METRICS_PORT: int = 9109  # 제보 워커 지표 포트(0 이면 끔, ADR-175)
    REPORT_QUEUE_LIMIT: int = 24  # 미처리(처리 중+대기) 이만큼이면 큐에 안 넣고 웹이 규칙 정리기로
    REPORT_WORKER_ALIVE_SECONDS: int = 15  # 워커 생존 키 TTL(워커가 이 주기의 1/3마다 갱신)
    ROOM_CAPACITY: int = 20
    SPECTATOR_CAPACITY: int = 100
    TOTAL_CONNECTION_CAP: int = 300  # 전 방 합계 동시 접속 상한(초과 시 server_busy, docs/10 §1.3)
    ROOM_IDLE_REAP_SECONDS: int = 600  # 빈 방은 이 시간 뒤 정리(강남 광장은 유지)
    # 초대 전용 사내 익명방 (ADR-151, docs/13). 값은 메모리 보호·남용 방지용 제안값.
    INVITE_CAPACITY: int = 15  # 정원(관전 없음)
    INVITE_MAX_OPEN: int = 50  # 동시에 열린 초대 방 전체 상한
    INVITE_CREATES_PER_SESSION_HOUR: int = 3  # 세션당 시간당 생성 수
    INVITE_CREATES_PER_IP_HOUR: int = 10  # 접속(IP)당 시간당 생성 수(회사 공유 IP를 감안해 넉넉히)
    INVITE_WARN_SECONDS: int = 300  # 만료 이만큼 전에 알림
    INVITE_SWEEP_SECONDS: int = 10  # 만료 검사 주기(0 이면 끔)
    INVITE_MAX_BANNED: int = 100  # 방당 내보내기 차단 목록 상한
    PLACES_SUMMARY_CACHE_SECONDS: int = 30  # GET /api/places/summary 캐시
    DIARY_CACHE_SECONDS: int = 45  # GET /api/diary 지역별 캐시(ADR-131)
    # 제보 보상 소품·수집첩 (ADR-167)
    TRINKET_DAILY_LIMIT: int = 3  # 수집첩(열쇠) 기준 하루(KST) 지급 상한
    TRINKET_DAILY_LIMIT_PER_IP: int = 9  # 접속(IP 해시) 기준 하루 상한(회사·집 공유 IP를 감안)
    TRINKET_REDEEM_FAILS_PER_IP: int = 5  # 접속당 틀린 코드 시도 상한(10분)
    TRINKET_REDEEM_FAILS_GLOBAL: int = 100  # 전체 틀린 코드 시도 상한(1시간): 분산 추측 방어
    TRINKET_TRANSFER_MAKES_PER_IP_HOUR: int = 10  # '새 코드 받기' 상한
    # 쪽지 (ADR-168)
    NOTE_TTL_SECONDS: int = 86400  # 24시간 뒤 사라짐
    NOTE_PLACE_MAX: int = 12  # 장소당 최대 장수(넘치면 가장 오래된 것부터 밀려남)
    NOTE_DAILY_LIMIT: int = 3  # 열쇠 기준 하루(KST) 쓰기 상한
    NOTE_DAILY_LIMIT_PER_IP: int = 9  # 접속(IP 해시) 기준 하루 쓰기 상한
    NOTE_REPORT_HIDE_COUNT: int = 3  # 서로 다른 사람의 신고가 이만큼이면 숨김
    NOTE_LIKES_PER_DAY: int = 100  # 열쇠 기준 하루 공감(취소 포함) 상한
    NOTE_LIKES_PER_DAY_IP: int = 300
    NOTE_REPORTS_PER_DAY: int = 10
    NOTE_REPORTS_PER_DAY_IP: int = 30
    NOTE_ACTION_MIN_INTERVAL_MS: int = 1000  # 한 연결의 쪽지 요청 최소 간격
    NOTE_SWEEP_SECONDS: int = 60  # 만료 정리 주기(0이면 끔)
    PROP_WINDOW_MINUTES: int = 60
    PROP_MIN_DISTINCT_REPORTERS: int = 2
    REPORT_COOLDOWN_SECONDS: int = 300
    MOVE_MIN_INTERVAL_MS: int = 100
    MOVE_BURST_MS: int = 500  # 지연·지터로 이동이 뭉쳐 와도 허용하는 폭(ADR-135)
    CHAT_MIN_INTERVAL_MS: int = 1000
    BOARD_REFRESH_SECONDS: int = 60
    REPORT_RETENTION_DAYS: int = 7
    NICKNAME_TAG_SECRET: str = ""
    NICKNAME_TAG_SECRET_PATH: Path = Path("data/nickname_tag_secret")
    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    USE_FAKE_REDIS: bool = False
    SQLITE_PATH: Path = Path("data/weather_chat.db")
    MAP_PATH: Path = Path("../client/public/assets/maps/gangnam_plaza.json")
    CLIENT_DIST_PATH: Path = Path("../client/dist")
    # 기상청 단기예보 실황 (ADR-050). auto = 키가 있으면 real, 없으면 off.
    KMA_PROVIDER: Literal["auto", "real", "mock", "off"] = "auto"
    KMA_API_KEY: SecretStr = Field(
        default=SecretStr(""),
        validation_alias=AliasChoices("WEATHER_OPEN_API_KEY", "WC_KMA_API_KEY"),
    )
    KMA_ENDPOINT: str = Field(
        default="https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0",
        validation_alias=AliasChoices("WEATHER_OPEN_API_ENDPOINT", "WC_KMA_ENDPOINT"),
    )
    KMA_NX: int = 61  # 강남구 격자
    KMA_NY: int = 126
    KMA_REFRESH_SECONDS: int = 600  # 0 이면 주기 작업 끔
    KMA_MAX_BACKOFF_SECONDS: int = 1800
    KMA_STALE_SECONDS: int = 5400  # 마지막 성공이 이보다 오래되면 '지연'
    KMA_TIMEOUT_SECONDS: float = 8
    KMA_DAILY_CALL_BUDGET: int = 8000  # 하루 호출 상한(80%↑ 비강남 20분, 상한 도달 시 중지)
    KMA_ACTIVE_WINDOW_SECONDS: int = 1800  # 비강남 격자는 마지막 활동 후 이 시간 동안만 수집
    KMA_MAX_CONCURRENCY: int = 2  # 동시 기상청 호출 수
    KMA_MOCK_TEMP: float | None = None  # mock 일 때 모든 격자 기온 고정(데모·테스트용)
    KMA_MOCK_WIND: float | None = None  # mock 일 때 모든 격자 풍속(m/s) 고정
    # 건의함 관리자 비밀값 (ADR-121). 무작위 64자. 비었거나 32자 미만이면 관리자 기능을 모두 끈다.
    BOARD_ADMIN_TOKEN: SecretStr = Field(
        default=SecretStr(""),
        validation_alias=AliasChoices("BOARD_ADMIN_TOKEN", "WC_BOARD_ADMIN_TOKEN"),
    )

    @model_validator(mode="after")
    def _validate(self) -> "Settings":
        if self.LLM_PROVIDER == "vllm" and not self.VLLM_MODEL.strip():
            raise ValueError("LLM_PROVIDER=vllm 이면 VLLM_MODEL 이 필요합니다")
        # 상대 경로는 실행 위치가 아닌 server/ 기준 절대 경로로 해석
        self.SQLITE_PATH = _resolve(self.SQLITE_PATH)
        self.NICKNAME_TAG_SECRET_PATH = _resolve(self.NICKNAME_TAG_SECRET_PATH)
        self.MAP_PATH = _resolve(self.MAP_PATH)
        self.CLIENT_DIST_PATH = _resolve(self.CLIENT_DIST_PATH)
        return self


def _resolve(p: Path) -> Path:
    p = p.expanduser()
    return p if p.is_absolute() else Path(__file__).resolve().parent.parent.joinpath(p).resolve()
