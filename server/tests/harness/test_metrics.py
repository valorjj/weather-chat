"""ADR-173: 하네스 지표(요청 수·지연·세마포어·토큰·노출 포트)."""

import asyncio
import json
import socket
import urllib.request

import httpx
import pytest

from app import metrics
from app.harness.pipeline import run_harness
from app.harness.providers import LimitedProvider, ProviderBusy
from app.harness.providers.mock import MockLLMProvider
from app.harness.providers.vllm import VllmProvider

GOOD = {
    "region_code": "SEOUL_GANGNAM",
    "region_label": "강남구",
    "weather_mood": "SUDDEN_RAIN",
    "forecast_gap": "UNEXPECTED_PRECIPITATION_OR_WIND",
    "summary_line": "비가 내리는 중이에요",
    "keywords": ["소나기"],
    "gear_props": ["UMBRELLA"],
    "board_callout": "우산 챙겨요",
    "safety_flag": False,
}
NO_USAGE = object()


def val(name: str, **labels) -> float:
    return metrics.REGISTRY.get_sample_value(name, labels) or 0.0


def requests(outcome: str, reason: str) -> float:
    return val("wc_harness_requests_total", outcome=outcome, reason=reason)


def vllm(handler, model="m-test") -> VllmProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return VllmProvider("http://vllm.test/v1", model, timeout=1, client=client)


def chat(usage=NO_USAGE, content=None) -> httpx.Response:
    body = {"choices": [{"message": {"content": json.dumps(content or GOOD)}}]}
    if usage is not NO_USAGE:
        body["usage"] = usage
    return httpx.Response(200, json=body)


class Stub:
    def __init__(self, exc):
        self.exc = exc

    async def generate(self, text, location_hint, **kw):
        raise self.exc


async def test_mock_counts_llm_and_duration():
    before, count = requests("llm", "ok"), val("wc_harness_duration_seconds_count")
    await run_harness("갑자기 비가 와요", "", MockLLMProvider())
    assert requests("llm", "ok") == before + 1
    assert val("wc_harness_duration_seconds_count") == count + 1


async def test_empty_text_is_fallback_reason():
    before = requests("fallback", "empty_text")
    await run_harness("   ", "", MockLLMProvider())
    assert requests("fallback", "empty_text") == before + 1


@pytest.mark.parametrize(
    "exc,text,outcome,reason",
    [
        (httpx.ReadTimeout("t"), "비와요 우산", "rules", "timeout"),
        (TimeoutError(), "점심 뭐 먹지", "fallback", "timeout"),
        (ProviderBusy(), "비와요 우산", "rules", "busy"),
        (ProviderBusy(), "점심 뭐 먹지", "fallback", "busy"),
        (httpx.ConnectError("c"), "비와요 우산", "rules", "connect_error"),
        (RuntimeError("x"), "비와요 우산", "rules", "provider_error"),
    ],
)
async def test_failure_reasons(exc, text, outcome, reason):
    before = requests(outcome, reason)
    await run_harness(text, "", Stub(exc))
    assert requests(outcome, reason) == before + 1


@pytest.mark.parametrize(
    "handler,reason",
    [
        (lambda r: httpx.Response(500, text="e"), "http_error"),
        (lambda r: httpx.Response(200, json={"x": 1}), "bad_response"),
        (
            lambda r: httpx.Response(200, json={"choices": [{"message": {"content": "no"}}]}),
            "bad_response",
        ),
    ],
)
async def test_vllm_error_reasons(handler, reason):
    before = requests("fallback", reason)
    await run_harness("점심 뭐 먹지", "", vllm(handler))
    assert requests("fallback", reason) == before + 1


async def test_schema_invalid_and_postprocess():
    before = requests("fallback", "schema_invalid")
    await run_harness("점심", "", vllm(lambda r: chat(content={**GOOD, "weather_mood": "SUNNY"})))
    assert requests("fallback", "schema_invalid") == before + 1
    before = requests("fallback", "postprocess")
    await run_harness("점심", "", vllm(lambda r: chat(content={**GOOD, "keywords": [" "]})))
    assert requests("fallback", "postprocess") == before + 1


async def test_vllm_http_and_usage_histograms():
    model = "m-usage"
    p = vllm(lambda r: chat(usage={"prompt_tokens": 1500, "completion_tokens": 120}), model)
    await run_harness("갑자기 비가 와요", "", p)
    assert val("wc_vllm_http_duration_seconds_count", model=model, status="ok") == 1
    assert val("wc_vllm_prompt_tokens_sum", model=model) == 1500
    assert val("wc_vllm_completion_tokens_sum", model=model) == 120


@pytest.mark.parametrize(
    "usage", [NO_USAGE, None, "x", {}, {"prompt_tokens": "9"}, {"prompt_tokens": -1}]
)
async def test_usage_missing_or_malformed_is_safe(usage):
    model = f"m-bad-{abs(hash(str(usage)))}"
    r = await run_harness("갑자기 비가 와요", "", vllm(lambda r: chat(usage=usage), model))
    assert not r.is_fallback
    assert val("wc_vllm_prompt_tokens_count", model=model) == 0
    assert val("wc_vllm_completion_tokens_count", model=model) == 0


async def test_vllm_http_error_status_label():
    model = "m-err"
    await run_harness("점심", "", vllm(lambda r: httpx.Response(500, text="e"), model))
    assert val("wc_vllm_http_duration_seconds_count", model=model, status="error") == 1


class Slow:
    async def generate(self, text, location_hint, **kw):
        await asyncio.sleep(0.05)
        return {"ok": True}


async def test_semaphore_gauges_and_wait():
    p = LimitedProvider(Slow(), max_concurrency=1, max_queue=5)
    waits = val("wc_vllm_semaphore_wait_seconds_count")
    tasks = [asyncio.create_task(p.generate("a", "")) for _ in range(3)]
    await asyncio.sleep(0.01)
    assert val("wc_vllm_inflight") == 1 and val("wc_vllm_waiting") == 2
    await asyncio.gather(*tasks)
    assert val("wc_vllm_inflight") == 0 and val("wc_vllm_waiting") == 0
    assert val("wc_vllm_semaphore_wait_seconds_count") == waits + 3


async def test_busy_does_not_leak_gauges():
    p = LimitedProvider(Slow(), max_concurrency=1, max_queue=0)
    first = asyncio.create_task(p.generate("a", ""))
    await asyncio.sleep(0.01)
    with pytest.raises(ProviderBusy):
        await p.generate("b", "")
    await first
    assert val("wc_vllm_waiting") == 0 and val("wc_vllm_inflight") == 0


async def test_cancel_while_waiting_restores_gauges():
    p = LimitedProvider(Slow(), max_concurrency=1, max_queue=5)
    first = asyncio.create_task(p.generate("a", ""))
    await asyncio.sleep(0.01)
    waiter = asyncio.create_task(p.generate("b", ""))
    await asyncio.sleep(0.01)
    waiter.cancel()
    await asyncio.gather(waiter, return_exceptions=True)
    await first
    assert val("wc_vllm_waiting") == 0 and val("wc_vllm_inflight") == 0


def test_no_personal_labels():
    for metric in metrics.REGISTRY.collect():
        for s in metric.samples:
            assert set(s.labels) <= {"outcome", "reason", "model", "status", "path", "le"}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_metrics_port_off_and_on():
    assert metrics.start_metrics_server(0) is None
    port = _free_port()
    stop = metrics.start_metrics_server(port)
    assert stop is not None
    try:
        body = urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=2).read()
        assert b"wc_harness_requests_total" in body
        # 포트가 이미 쓰이는 중이어도 앱은 죽지 않는다
        assert metrics.start_metrics_server(port) is None
    finally:
        stop()


def test_public_app_does_not_expose_metrics(client):
    r = client.get("/metrics")
    assert "wc_harness" not in r.text
