"""정본 JSON Schema ↔ Pydantic 모델 일치 검증."""

import copy
import typing

import pytest
from pydantic import ValidationError

from app.harness.schema import WeatherReportHarnessOutput, fallback_output, load_schema

SCHEMA = load_schema()


def _validate_json_schema(value, schema) -> bool:
    """정본이 쓰는 키워드(type/enum/maxLength/min·maxItems/required/additionalProperties)만 지원."""
    t = schema.get("type")
    if "enum" in schema and value not in schema["enum"]:
        return False
    if t == "object":
        if not isinstance(value, dict):
            return False
        if any(k not in value for k in schema.get("required", [])):
            return False
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(props):
            return False
        return all(_validate_json_schema(v, props[k]) for k, v in value.items() if k in props)
    if t == "array":
        if not isinstance(value, list):
            return False
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10**9):
            return False
        return all(_validate_json_schema(v, schema["items"]) for v in value)
    if t == "string":
        return isinstance(value, str) and len(value) <= schema.get("maxLength", 10**9)
    if t == "boolean":
        return isinstance(value, bool)
    return True


def _pydantic_ok(data) -> bool:
    try:
        WeatherReportHarnessOutput.model_validate(data)
    except ValidationError:
        return False
    return True


def _field_info():
    return WeatherReportHarnessOutput.model_fields


def _literal_values(annotation) -> list[str]:
    return list(typing.get_args(annotation))


def _constraint(field, attr):
    for m in field.metadata:
        if hasattr(m, attr):
            return getattr(m, attr)
    return None


def test_required_matches_model_fields():
    assert set(SCHEMA["required"]) == set(_field_info())
    assert set(SCHEMA["properties"]) == set(_field_info())
    assert SCHEMA["additionalProperties"] is False
    assert WeatherReportHarnessOutput.model_config["extra"] == "forbid"


@pytest.mark.parametrize(
    "name", ["region_code", "weather_mood", "forecast_gap"]
)
def test_enum_fields_match(name):
    assert _literal_values(_field_info()[name].annotation) == SCHEMA["properties"][name]["enum"]


def test_gear_props_items_enum_matches():
    item = typing.get_args(_field_info()["gear_props"].annotation)[0]  # list[Literal] → Literal
    assert _literal_values(item) == SCHEMA["properties"]["gear_props"]["items"]["enum"]


@pytest.mark.parametrize(
    ("name", "max_len"),
    [("region_label", 20), ("summary_line", 45), ("board_callout", 24)],
)
def test_string_max_length_matches(name, max_len):
    assert SCHEMA["properties"][name]["maxLength"] == max_len
    base = fallback_output().model_dump()
    base[name] = "가" * max_len
    assert _pydantic_ok(base)
    base[name] = "가" * (max_len + 1)
    assert not _pydantic_ok(base)


def test_array_bounds_match():
    kw = SCHEMA["properties"]["keywords"]
    gp = SCHEMA["properties"]["gear_props"]
    assert (kw["minItems"], kw["maxItems"], kw["items"]["maxLength"]) == (1, 4, 10)
    assert gp["maxItems"] == 3 and "minItems" not in gp
    # 경계 확인
    base = fallback_output().model_dump()
    for n, ok in [(0, False), (1, True), (4, True), (5, False)]:
        assert _pydantic_ok({**base, "keywords": ["가"] * n}) is ok
    for n, ok in [(0, True), (3, True), (4, False)]:
        assert _pydantic_ok({**base, "gear_props": ["UMBRELLA"] * n}) is ok


def _valid_base() -> dict:
    return fallback_output().model_dump()


def _mutated(**changes) -> dict:
    d = copy.deepcopy(_valid_base())
    d.update(changes)
    return d


VALID = [
    _valid_base(),
    _mutated(weather_mood="HEAVY_RAIN_WIND", forecast_gap="UNEXPECTED_PRECIPITATION_OR_WIND"),
    _mutated(keywords=["가나다라마바사아자차"] * 4),
    _mutated(gear_props=["UMBRELLA", "MUFFLER", "GLOVES"]),
    _mutated(summary_line="가" * 45, board_callout="나" * 24, region_label="다" * 20),
    _mutated(safety_flag=True, gear_props=["NONE"]),
    _mutated(keywords=[""]),  # 정본은 빈 문자열 허용(후처리에서 제거)
]
INVALID = [
    _mutated(region_code="BUSAN"),
    _mutated(weather_mood="SUNNY"),
    _mutated(forecast_gap="SAME"),
    _mutated(summary_line="가" * 46),
    _mutated(keywords=[]),
    _mutated(keywords=["가"] * 5),
    _mutated(keywords=["가" * 11]),
    _mutated(gear_props=["UMBRELLA"] * 4),
    _mutated(gear_props=["HAT"]),
    _mutated(board_callout="가" * 25),
    _mutated(safety_flag="false"),
    _mutated(safety_flag=1),
    {k: v for k, v in _valid_base().items() if k != "safety_flag"},
    {**_valid_base(), "extra": 1},
]


@pytest.mark.parametrize("sample", VALID)
def test_valid_samples_agree(sample):
    assert _validate_json_schema(sample, SCHEMA) is True
    assert _pydantic_ok(sample) is True


@pytest.mark.parametrize("sample", INVALID)
def test_invalid_samples_agree(sample):
    assert _validate_json_schema(sample, SCHEMA) is False
    assert _pydantic_ok(sample) is False


def test_fallback_fixed_values():
    fb = fallback_output()
    assert fb.model_dump() == {
        "region_code": "SEOUL_GANGNAM",
        "region_label": "강남구",
        "weather_mood": "UNCLEAR",
        "forecast_gap": "MATCHES_FORECAST",
        "summary_line": "제보를 정리하지 못했어요",
        "keywords": ["확인중"],
        "gear_props": [],
        "board_callout": "",
        "safety_flag": False,
    }
    assert _validate_json_schema(fb.model_dump(), SCHEMA)
