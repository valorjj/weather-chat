import json

import httpx
import pytest

from app.config import Settings
from app.harness.pipeline import postprocess, run_harness
from app.harness.providers import build_provider
from app.harness.providers.limited import ProviderBusy
from app.harness.providers.mock import MockLLMProvider
from app.harness.providers.vllm import VllmProvider
from app.harness.schema import fallback_output, load_model_schema, load_schema
from app.regions import get_region


def good(**changes) -> dict:
    d = {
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
    d.update(changes)
    return d


class StubProvider:
    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.calls = result, exc, []

    async def generate(self, text, location_hint):
        self.calls.append((text, location_hint))
        if self.exc:
            raise self.exc
        return self.result


def vllm_provider(handler) -> VllmProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return VllmProvider("http://vllm.test/v1", "test-model", timeout=1, client=client)


def chat_response(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


# ---- run_harness ----


async def test_mock_end_to_end_not_fallback():
    r = await run_harness("  갑자기   비가 와요 ", "역삼역", MockLLMProvider())
    assert not r.is_fallback
    assert r.output.weather_mood == "SUDDEN_RAIN"
    assert r.masked_text == "갑자기 비가 와요" and r.masked_location == "역삼역"


async def test_masks_both_text_and_location_before_provider():
    stub = StubProvider(good())
    r = await run_harness("010-1234-5678 로 연락, 비와요", "101동 1203호", stub)
    assert stub.calls == [(r.masked_text, r.masked_location)]
    assert "010" not in r.masked_text and "***" in r.masked_text
    assert "1203" not in r.masked_location and r.masked_location == "***"


async def test_truncates_input_to_limits():
    stub = StubProvider(good())
    r = await run_harness("가" * 300, "나" * 100, stub)
    assert len(r.masked_text) == 120 and len(r.masked_location) == 30


async def test_empty_text_is_fallback_without_calling_provider():
    stub = StubProvider(good())
    r = await run_harness("   ", "", stub)
    assert r.is_fallback and stub.calls == []


@pytest.mark.parametrize(
    "stub",
    [
        StubProvider(result="not a dict"),
        StubProvider(result=good(weather_mood="SUNNY")),
        StubProvider(result=good(extra_field=1)),
        StubProvider(result=good(keywords=[" ", ""])),
        StubProvider(result=good(safety_flag="no")),
    ],
)
async def test_failures_fall_back(stub):
    r = await run_harness("점심 뭐 먹지", "", stub)
    assert r.is_fallback and r.output == fallback_output()


# ---- 후처리 보정 ----


async def test_postprocess_region_forced_and_truncation():
    r = await run_harness(
        "비와요",
        "",
        StubProvider(
            good(
                region_code="BUSAN",
                region_label="부산광역시 해운대구 어디어디",
                summary_line="가" * 80,
                board_callout="나" * 50,
                keywords=["가" * 30],
            )
        ),
    )
    assert not r.is_fallback
    assert r.output.region_code == "SEOUL_GANGNAM" and r.output.region_label == "강남구"
    assert len(r.output.summary_line) == 45 and len(r.output.board_callout) == 24
    assert r.output.keywords == ["가" * 10]


async def test_postprocess_keywords_and_gear_cleanup():
    r = await run_harness(
        "비와요",
        "",
        StubProvider(
            good(
                keywords=["비", "", " ", "비", "바람"],
                gear_props=["NONE", "UMBRELLA", "UMBRELLA", "NONE"],
            )
        ),
    )
    assert r.output.keywords == ["비", "바람"]
    assert r.output.gear_props == ["UMBRELLA"]


def test_postprocess_only_none_kept_and_empty_keywords():
    assert postprocess(good(gear_props=["NONE", "NONE"]))["gear_props"] == ["NONE"]
    assert postprocess(good(keywords=["", " "])) is None


# ---- VllmProvider ----


async def test_vllm_request_shape_and_success():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return chat_response(json.dumps(good(), ensure_ascii=False))

    r = await run_harness("비와요", "역삼", vllm_provider(handler))
    assert not r.is_fallback
    body = seen["body"]
    assert seen["url"] == "http://vllm.test/v1/chat/completions"
    assert body["model"] == "test-model" and body["temperature"] == 0.2
    assert body["max_tokens"] == 400
    rf = body["response_format"]
    assert rf["type"] == "json_schema"
    assert rf["json_schema"]["name"] == "WeatherReportHarnessOutput"
    assert rf["json_schema"]["schema"] == load_model_schema()
    assert body["messages"][0]["role"] == "system"
    assert "safety_flag" in body["messages"][0]["content"]
    assert "비와요" in body["messages"][-1]["content"]  # 마지막이 실제 입력(앞은 few-shot)
    roles = [m["role"] for m in body["messages"]]
    assert roles[1:-1] == ["user", "assistant"] * ((len(roles) - 2) // 2)


def test_few_shot_examples_match_model_schema():
    from app.harness.providers.vllm import FEW_SHOT
    from app.harness.schema import WeatherReportHarnessOutput

    assert FEW_SHOT
    for _user, answer in FEW_SHOT:
        data = json.loads(answer)
        assert not {"region_code", "region_label"} & set(data)  # 모델은 지역을 답하지 않는다
        assert set(data) == set(load_model_schema()["required"])
        out = WeatherReportHarnessOutput.model_validate(
            {**data, "region_code": "SEOUL_GANGNAM", "region_label": "강남구"}
        )
        assert out.gear_props == ["NONE"] or "NONE" not in out.gear_props


# ---- 정본 계약 vs 모델용 스키마 (ADR-188) ----


def test_model_schema_has_no_region_fields_but_canonical_keeps_them():
    model, canon = load_model_schema(), load_schema()
    for key in ("region_code", "region_label"):
        assert key not in model["properties"] and key not in model["required"]
        assert key in canon["properties"] and key in canon["required"]
    assert set(canon["properties"]) - set(model["properties"]) == {"region_code", "region_label"}
    assert model["additionalProperties"] is False


async def test_canonical_output_gets_server_region_when_model_omits_it():
    raw = good()
    del raw["region_code"], raw["region_label"]
    r = await run_harness("비와요", "수원역", StubProvider(raw), region=get_region("GG_SUWON"))
    assert not r.is_fallback
    assert (r.output.region_code, r.output.region_label) == ("GG_SUWON", "수원시")


async def test_server_region_wins_when_model_returns_region():
    raw = good(region_code="SEOUL_MAPO", region_label="엉뚱구")
    r = await run_harness("비와요", "수원역", StubProvider(raw), region=get_region("GG_SUWON"))
    assert not r.is_fallback
    assert (r.output.region_code, r.output.region_label) == ("GG_SUWON", "수원시")
    raw = good(region_code="NOWHERE", region_label="가" * 50)  # 형식이 틀린 값도 무시
    r = await run_harness("비와요", "역삼", StubProvider(raw))
    assert (r.output.region_code, r.output.region_label) == ("SEOUL_GANGNAM", "강남구")


async def test_vllm_response_without_region_fields_passes_end_to_end():
    raw = good()
    del raw["region_code"], raw["region_label"]
    r = await run_harness(
        "비와요", "", vllm_provider(lambda req: chat_response(json.dumps(raw, ensure_ascii=False)))
    )
    assert not r.is_fallback and r.output.region_code == "SEOUL_GANGNAM"


def test_is_valid_model_output_ignores_region_fields():
    from app.harness.schema import is_valid_model_output

    raw = good()
    del raw["region_code"], raw["region_label"]
    assert is_valid_model_output(raw)  # 지역 필드가 없어도 유효
    assert is_valid_model_output(good())  # 있어도 무시
    assert not is_valid_model_output({**raw, "weather_mood": "SUNNY"})
    assert not is_valid_model_output(None)


async def test_mock_and_rules_output_keep_canonical_contract():
    r = await run_harness("갑자기 비가 와요", "역삼", MockLLMProvider())
    assert r.output.region_code == "SEOUL_GANGNAM" and r.output.region_label == "강남구"
    raw = await MockLLMProvider().generate("갑자기 비가 와요", "역삼", get_region("GG_SUWON"))
    assert (raw["region_code"], raw["region_label"]) == ("GG_SUWON", "수원시")  # 정본 계약 그대로


@pytest.mark.parametrize(
    "handler",
    [
        lambda req: chat_response("이건 JSON이 아님"),
        lambda req: chat_response(json.dumps(good(weather_mood="SUNNY"))),
        lambda req: chat_response("[1, 2]"),
        lambda req: httpx.Response(500, text="err"),
        lambda req: httpx.Response(200, json={"unexpected": 1}),
    ],
    ids=["not-json", "schema-violation", "not-object", "5xx", "bad-shape"],
)
async def test_vllm_errors_fall_back(handler):
    r = await run_harness("점심 뭐 먹지", "", vllm_provider(handler))
    assert r.is_fallback and r.output == fallback_output()


async def test_vllm_timeout_falls_back():
    def handler(request):
        raise httpx.ReadTimeout("timeout", request=request)

    r = await run_harness("점심 뭐 먹지", "", vllm_provider(handler))
    assert r.is_fallback


# ---- build_provider ----


def test_build_provider():
    assert isinstance(build_provider(Settings(_env_file=None)), MockLLMProvider)
    p = build_provider(
        Settings(_env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="m", VLLM_BASE_URL="http://x/v1/")
    )
    assert isinstance(p._inner, VllmProvider)  # LimitedProvider 로 감싸짐 (ADR-036)


@pytest.mark.vllm
async def test_real_vllm_smoke():
    settings = Settings()
    if settings.LLM_PROVIDER != "vllm":
        pytest.skip("WC_LLM_PROVIDER=vllm 필요")
    r = await run_harness("강남역에 갑자기 비와요", "", build_provider(settings))
    assert not r.is_fallback


# ---- ADR-096: vLLM 불통 → 규칙 정리기 예비 ----


@pytest.mark.parametrize(
    "exc",
    [TimeoutError(), RuntimeError("boom"), httpx.ConnectTimeout("x"), ProviderBusy()],
)
@pytest.mark.parametrize(
    "text,mood",
    [
        ("지금 비오거든? 비와서 우산 챙겨야함", "SUDDEN_RAIN"),
        ("추워요 장갑 필요", "BITING_COLD"),
        ("눈 와요 미끄러워", "SNOW_SLIPPERY"),
        ("바람 너무 세요", "CHILLY_WIND"),
        ("오늘 너무 더워요", "HOT"),
    ],
)
async def test_vllm_down_rules_backup(exc, text, mood):
    r = await run_harness(text, "", StubProvider(exc=exc))
    assert not r.is_fallback and r.source == "rules"
    assert r.output.weather_mood == mood


@pytest.mark.parametrize("exc", [TimeoutError(), ProviderBusy()])
async def test_vllm_down_unmatched_is_fallback(exc):
    r = await run_harness("점심 뭐 먹지", "", StubProvider(exc=exc))
    assert r.is_fallback and r.source == "fallback" and r.output == fallback_output()


async def test_llm_success_source_is_llm():
    r = await run_harness("비와요", "", StubProvider(result=good()))
    assert r.source == "llm"
