"""하네스 측정 지표 (ADR-172·173). Prometheus 가 별도 포트에서 긁어 간다.

라벨에는 고정된 소수 값(outcome·reason·model)만 쓴다. 사용자 글·닉네임·IP·지역은 넣지 않는다.
uvicorn 단일 프로세스를 전제로 한다(멀티 워커면 프로세스마다 값이 따로 쌓인다).
"""

import logging
from collections.abc import Callable
from http.server import HTTPServer

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, start_http_server

logger = logging.getLogger(__name__)

REGISTRY = CollectorRegistry()

_LATENCY = (0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)

REQUESTS = Counter(
    "wc_harness_requests_total",
    "하네스 제보 처리 수 (outcome: llm/rules/fallback, reason: 처리 결과의 원인)",
    ["outcome", "reason"],
    registry=REGISTRY,
)
HARNESS_SECONDS = Histogram(
    "wc_harness_duration_seconds",
    "하네스 전체 지연(전처리~후처리·예비 경로 포함)",
    buckets=_LATENCY,
    registry=REGISTRY,
)
VLLM_HTTP_SECONDS = Histogram(
    "wc_vllm_http_duration_seconds",
    "vLLM HTTP 호출 지연(세마포어 대기 제외)",
    ["model", "status"],
    buckets=_LATENCY,
    registry=REGISTRY,
)
SEM_WAIT_SECONDS = Histogram(
    "wc_vllm_semaphore_wait_seconds",
    "vLLM 동시 호출 상한 세마포어 대기 시간",
    buckets=(0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8),
    registry=REGISTRY,
)
INFLIGHT = Gauge("wc_vllm_inflight", "vLLM 처리 중 요청 수", registry=REGISTRY)
WAITING = Gauge("wc_vllm_waiting", "세마포어 대기 중 요청 수", registry=REGISTRY)
PROMPT_TOKENS = Histogram(
    "wc_vllm_prompt_tokens",
    "vLLM 응답 usage.prompt_tokens",
    ["model"],
    buckets=(256, 512, 768, 1024, 1280, 1536, 2048, 2560, 3072, 4096),
    registry=REGISTRY,
)
COMPLETION_TOKENS = Histogram(
    "wc_vllm_completion_tokens",
    "vLLM 응답 usage.completion_tokens",
    ["model"],
    buckets=(8, 16, 32, 64, 96, 128, 160, 200, 256, 320, 400),
    registry=REGISTRY,
)

# 제보 비동기 처리 (ADR-175). 라벨은 path 하나(async|inline_busy|inline_no_worker)뿐.
REPORT_PATH = Counter(
    "wc_report_path_total",
    "제보 처리 경로 (async: 큐+워커, inline_busy: 역압으로 웹이 규칙 정리기, "
    "inline_no_worker: 워커 없음·Redis 오류로 웹이 직접 처리)",
    ["path"],
    registry=REGISTRY,
)
QUEUE_DEPTH = Gauge(
    "wc_report_queue_depth", "제보 큐 미처리 작업 수(대기 + 처리 중)", registry=REGISTRY
)
QUEUE_WAIT_SECONDS = Histogram(
    "wc_report_queue_wait_seconds",
    "큐에 들어간 뒤 워커가 처리를 시작하기까지의 대기 시간",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16),
    registry=REGISTRY,
)
REPORT_E2E_SECONDS = Histogram(
    "wc_report_e2e_seconds",
    "비동기 제보의 종단 지연(큐 접수 ~ 결과 발행)",
    buckets=_LATENCY + (15, 30),
    registry=REGISTRY,
)


def observe_usage(model: str, usage: object) -> None:
    """usage 가 없거나 모양이 달라도(None·비 dict·음수·비수치) 조용히 건너뛴다."""
    if not isinstance(usage, dict):
        return
    for key, hist in (("prompt_tokens", PROMPT_TOKENS), ("completion_tokens", COMPLETION_TOKENS)):
        n = usage.get(key)
        if isinstance(n, int) and not isinstance(n, bool) and n >= 0:
            hist.labels(model).observe(n)


def start_metrics_server(port: int, host: str = "127.0.0.1") -> Callable[[], None] | None:
    """별도 포트에서 /metrics 를 연다. 0 이면 끔. 포트가 막혀 있어도 앱은 계속 뜬다.

    돌려주는 함수를 부르면 서버를 닫는다(끈 경우 None).
    """
    if port <= 0:
        return None
    try:
        server, thread = start_http_server(port, addr=host, registry=REGISTRY)
    except OSError as exc:
        logger.warning("지표 포트 %s:%s 를 열지 못함(%s) — 지표 노출 없이 계속", host, port, exc)
        return None
    assert isinstance(server, HTTPServer)
    logger.info("지표 노출 %s:%s", host, port)

    def stop() -> None:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    return stop
