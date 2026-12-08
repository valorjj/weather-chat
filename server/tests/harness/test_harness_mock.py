import pytest

from app.harness.providers.mock import MockLLMProvider
from app.harness.schema import WeatherReportHarnessOutput


@pytest.mark.parametrize(
    ("text", "mood", "gap", "gear"),
    [
        ("갑자기 비가 와요", "SUDDEN_RAIN", "UNEXPECTED_PRECIPITATION_OR_WIND", ["UMBRELLA"]),
        ("우산 필수", "SUDDEN_RAIN", "UNEXPECTED_PRECIPITATION_OR_WIND", ["UMBRELLA"]),
        ("칼바람 분다", "CHILLY_WIND", "COLDER_THAN_FORECAST", ["MUFFLER"]),
        ("너무 춥다", "BITING_COLD", "COLDER_THAN_FORECAST", ["GLOVES", "HEAVY_COAT"]),
        ("손이 얼어요", "BITING_COLD", "COLDER_THAN_FORECAST", ["GLOVES", "HEAVY_COAT"]),
        ("눈와서 미끄러워", "SNOW_SLIPPERY", "UNEXPECTED_PRECIPITATION_OR_WIND", ["NONE"]),
        ("후덥지근해", "HUMID_STUFFY", "WARMER_OR_HUMIDER_THAN_FORECAST", ["NONE"]),
        ("산책하기 좋아요", "MILD_OK", "MATCHES_FORECAST", ["NONE"]),
    ],
)
async def test_mock_rules(text, mood, gap, gear):
    out = await MockLLMProvider().generate(text, "")
    assert (out["weather_mood"], out["forecast_gap"], out["gear_props"]) == (mood, gap, gear)
    model = WeatherReportHarnessOutput.model_validate(out)
    assert 1 <= len(model.keywords) <= 4 and all(len(k) <= 10 for k in model.keywords)


async def test_mock_deterministic_and_keywords_from_input():
    p = MockLLMProvider()
    a = await p.generate("칼바람 너무 심해요 바람막이 필수", "역삼역")
    b = await p.generate("칼바람 너무 심해요 바람막이 필수", "역삼역")
    assert a == b
    assert "칼바람" in a["keywords"]
    assert len(a["summary_line"]) <= 45 and len(a["board_callout"]) <= 24


async def test_mock_long_word_truncated():
    out = await MockLLMProvider().generate("비" + "가" * 30, "")
    assert all(len(k) <= 10 for k in out["keywords"])
    WeatherReportHarnessOutput.model_validate(out)
