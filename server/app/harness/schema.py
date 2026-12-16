"""`WeatherReportHarnessOutput` Pydantic 모델(검증용)과 폴백 카드. 정본은 *.schema.json."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from app.regions import DEFAULT_REGION_CODE, all_regions, get_region

SCHEMA_PATH = Path(__file__).with_name("weather_report.schema.json")

# 지역 코드 집합 = regions.json 전체(ADR-089). 정본 JSON Schema enum과 같아야 한다(테스트로 고정).
RegionCode = Literal[tuple(r.code for r in all_regions())]  # type: ignore[valid-type]
WeatherMood = Literal[
    "BITING_COLD",
    "CHILLY_WIND",
    "MILD_OK",
    "HOT",
    "HUMID_STUFFY",
    "SUDDEN_RAIN",
    "HEAVY_RAIN_WIND",
    "SNOW_SLIPPERY",
    "UNCLEAR",
]
ForecastGap = Literal[
    "MUCH_COLDER_THAN_FORECAST",
    "COLDER_THAN_FORECAST",
    "MATCHES_FORECAST",
    "WARMER_OR_HUMIDER_THAN_FORECAST",
    "UNEXPECTED_PRECIPITATION_OR_WIND",
]
GearProp = Literal[
    "NONE",
    "UMBRELLA",
    "MUFFLER",
    "GLOVES",
    "LIGHT_JACKET",
    "HEAVY_COAT",
    "MASK_OR_TISSUE",
]


class WeatherReportHarnessOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    region_code: RegionCode
    region_label: Annotated[str, StringConstraints(max_length=20)]
    weather_mood: WeatherMood
    forecast_gap: ForecastGap
    summary_line: Annotated[str, StringConstraints(max_length=45)]
    keywords: Annotated[
        list[Annotated[str, StringConstraints(max_length=10)]], Field(min_length=1, max_length=4)
    ]
    gear_props: Annotated[list[GearProp], Field(max_length=3)]
    board_callout: Annotated[str, StringConstraints(max_length=24)]
    safety_flag: bool


# 모델에게 묻지 않는 필드(ADR-188). 지역은 사용자가 고른 장소로 서버가 정하고 후처리가 채운다.
SERVER_FILLED_FIELDS = ("region_code", "region_label")


def load_schema() -> dict:
    """정본 JSON Schema를 그대로 읽는다 (하네스 밖으로 나가는 계약)."""
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_model_schema() -> dict:
    """vLLM `response_format`에 넘기는 모델용 스키마 = 정본에서 서버가 채우는 필드를 뺀 것."""
    schema = load_schema()
    schema["required"] = [k for k in schema["required"] if k not in SERVER_FILLED_FIELDS]
    schema["properties"] = {
        k: v for k, v in schema["properties"].items() if k not in SERVER_FILLED_FIELDS
    }
    return schema


def is_valid_model_output(raw: dict | None) -> bool:
    """모델 원시 응답이 모델용 스키마를 만족하는지(서버 채움 필드는 보지 않는다).

    지역값을 기본 지역으로 채워 정본 모델로 검증한다. 모델이 지역 필드를 내더라도 무시한다.
    """
    if not isinstance(raw, dict):
        return False
    default = get_region(DEFAULT_REGION_CODE)
    assert default is not None
    try:
        WeatherReportHarnessOutput.model_validate(
            {**raw, "region_code": default.code, "region_label": default.label}
        )
    except ValidationError:
        return False
    return True


def fallback_output(region_code: str = DEFAULT_REGION_CODE) -> WeatherReportHarnessOutput:
    """02-architecture.md §3 폴백 카드 고정값. 지역 코드·이름만 지역별."""
    region = get_region(region_code) or get_region(DEFAULT_REGION_CODE)
    assert region is not None
    return WeatherReportHarnessOutput(
        region_code=region.code,
        region_label=region.label,
        weather_mood="UNCLEAR",
        forecast_gap="MATCHES_FORECAST",
        summary_line="제보를 정리하지 못했어요",
        keywords=["확인중"],
        gear_props=[],
        board_callout="",
        safety_flag=False,
    )
