"""`WeatherReportHarnessOutput` Pydantic 모델(검증용)과 폴백 카드. 정본은 *.schema.json."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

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


def load_schema() -> dict:
    """정본 JSON Schema를 그대로 읽는다 (vLLM `response_format`에 전달)."""
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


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
