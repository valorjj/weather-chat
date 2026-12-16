"""하네스 지역화(R4, ADR-089): 코드·라벨 강제, 폴백 라벨, 스키마 enum 일치, 프롬프트."""

import json

from app.harness.pipeline import run_harness
from app.harness.providers.mock import MockLLMProvider
from app.harness.providers.vllm import (
    FEW_SHOT,
    SYSTEM_PROMPT,
    VllmProvider,
    build_few_shot,
    build_system_prompt,
)
from app.harness.schema import WeatherReportHarnessOutput, fallback_output, load_schema
from app.regions import all_regions, get_region

SUWON = get_region("GG_SUWON")
MAPO = get_region("SEOUL_MAPO")
GANGNAM = get_region("SEOUL_GANGNAM")


class WrongRegionProvider:
    """모델이 엉뚱한 지역을 내놓아도 서버가 덮어써야 한다."""

    def __init__(self):
        self.calls: list[tuple] = []

    async def generate(self, text, location_hint, region=None):
        self.calls.append((text, location_hint, region))
        raw = await MockLLMProvider().generate(text, location_hint, region)
        raw["region_code"], raw["region_label"] = "SEOUL_GANGNAM", "강남구"
        return raw


class LegacyProvider:
    """region 인자를 모르는 옛 시그니처."""

    async def generate(self, text, location_hint):
        return await MockLLMProvider().generate(text, location_hint)


class BrokenProvider:
    async def generate(self, text, location_hint, region=None):
        raise RuntimeError("boom")


def test_schema_enum_matches_regions_json():
    enum = load_schema()["properties"]["region_code"]["enum"]
    assert enum == [r.code for r in all_regions()]
    assert len(enum) == 37


async def test_region_code_label_forced():
    for region in (SUWON, MAPO):
        r = await run_harness("비 와요", "", WrongRegionProvider(), region=region)
        assert not r.is_fallback
        assert r.output.region_code == region.code
        assert r.output.region_label == region.label


async def test_default_region_unchanged_without_region_arg():
    r = await run_harness("비 와요", "역삼", LegacyProvider())
    assert (r.output.region_code, r.output.region_label) == ("SEOUL_GANGNAM", "강남구")
    explicit = await run_harness("비 와요", "역삼", MockLLMProvider(), region=GANGNAM)
    assert explicit.output == r.output


async def test_region_not_passed_to_provider_when_absent():
    p = WrongRegionProvider()
    await run_harness("비 와요", "", p)
    assert p.calls[0][2] is None
    await run_harness("비 와요", "", p, region=SUWON)
    assert p.calls[1][2] is SUWON


async def test_fallback_label_is_region():
    r = await run_harness("점심 뭐 먹지", "", BrokenProvider(), region=SUWON)
    assert r.is_fallback
    assert (r.output.region_code, r.output.region_label) == ("GG_SUWON", "수원시")
    empty = await run_harness("   ", "", MockLLMProvider(), region=MAPO)
    assert empty.is_fallback and empty.output.region_label == "마포구"
    assert fallback_output().region_label == "강남구"


async def test_place_label_only_when_hint_empty():
    p = WrongRegionProvider()
    await run_harness("비 와요", "", p, region=SUWON, place_label="수원역")
    await run_harness("비 와요", "행궁동", p, region=SUWON, place_label="수원역")
    assert p.calls[0][1] == "수원역"
    assert p.calls[1][1] == "행궁동"
    r = await run_harness("비 와요", "", p, region=SUWON, place_label="수원역")
    assert r.masked_location == ""  # 저장용은 사용자 입력 그대로


async def test_mock_reflects_region():
    raw = await MockLLMProvider().generate("비 와요", "", SUWON)
    assert (raw["region_code"], raw["region_label"]) == ("GG_SUWON", "수원시")
    WeatherReportHarnessOutput.model_validate(raw)


def test_every_region_validates():
    for region in all_regions():
        out = fallback_output(region.code)
        assert out.region_code == region.code


def test_default_prompt_unchanged():
    assert build_system_prompt(None) is SYSTEM_PROMPT
    assert build_system_prompt(GANGNAM) is SYSTEM_PROMPT
    assert "서울 강남구 체감날씨" in SYSTEM_PROMPT
    assert build_few_shot(None) is FEW_SHOT


def test_prompt_names_region():
    p = build_system_prompt(SUWON)
    assert "경기 수원시 체감날씨" in p
    assert "region_code" not in p and "region_label" not in p  # 지역 필드는 묻지 않는다
    assert "강남" not in p
    assert "서울 마포구 체감날씨" in build_system_prompt(MAPO)


def test_few_shot_localized():
    for user, assistant in build_few_shot(SUWON):
        a = json.loads(assistant)
        assert "region_code" not in a and "region_label" not in a
        assert "강남" not in user and "역삼" not in user
        assert "강남" not in assistant


def test_vllm_body_uses_region():
    body = VllmProvider("http://x/v1", "m")._body("비 와요", "", SUWON)
    assert "경기 수원시" in body["messages"][0]["content"]
    default = VllmProvider("http://x/v1", "m")._body("비 와요", "")
    assert default["messages"][0]["content"] == SYSTEM_PROMPT
