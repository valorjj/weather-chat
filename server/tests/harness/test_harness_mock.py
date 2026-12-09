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


async def test_mock_deterministic_and_canonical_keywords():
    p = MockLLMProvider()
    a = await p.generate("칼바람 너무 심해요 바람막이 필수", "역삼역")
    b = await p.generate("칼바람 너무 심해요 바람막이 필수", "역삼역")
    assert a == b
    assert a["keywords"] == ["칼바람", "바람"]
    assert len(a["summary_line"]) <= 45 and len(a["board_callout"]) <= 24


@pytest.mark.parametrize(
    ("text", "keywords"),
    [
        ("비가 갑자기 와요", ["비"]),
        ("소나기 때문에 우산 샀어요", ["우산", "소나기"]),
        ("너무 춥네요", ["추위"]),
        ("눈길이 미끄러워요", ["눈길"]),
        ("후덥지근해요", ["후덥지근"]),
        ("오늘은 괜찮네요", ["무난"]),
    ],
)
async def test_mock_keywords_are_canonical(text, keywords):
    out = await MockLLMProvider().generate(text, "")
    assert out["keywords"] == keywords


async def test_mock_long_word_does_not_leak_into_keywords():
    out = await MockLLMProvider().generate("비" + "가" * 30, "")
    assert out["keywords"] == ["비"]
    WeatherReportHarnessOutput.model_validate(out)


async def test_mock_hot_vs_humid():
    from app.harness.providers.mock import MockLLMProvider

    hot = await MockLLMProvider().generate("너무 더워요", "")
    assert hot["weather_mood"] == "HOT" and hot["keywords"] == ["더위"]
    humid = await MockLLMProvider().generate("덥고 습해요", "")
    assert humid["weather_mood"] == "HUMID_STUFFY"
