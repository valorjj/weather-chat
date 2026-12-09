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
    ROOM_CAPACITY: int = 20
    SPECTATOR_CAPACITY: int = 100
    PROP_WINDOW_MINUTES: int = 60
    PROP_MIN_DISTINCT_REPORTERS: int = 2
    REPORT_COOLDOWN_SECONDS: int = 300
    MOVE_MIN_INTERVAL_MS: int = 100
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
