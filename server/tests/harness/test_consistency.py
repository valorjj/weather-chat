# ruff: noqa: E501
import pytest

from app.harness.consistency import reconcile
from app.harness.pipeline import run_harness


def out(**kw) -> dict:
    d = {
        "region_code": "SEOUL_GANGNAM", "region_label": "강남구",
        "weather_mood": "MILD_OK", "forecast_gap": "COLDER_THAN_FORECAST",
        "summary_line": "더워 보이지만 실내가 차가워요", "keywords": ["더위"],
        "gear_props": ["NONE"], "board_callout": "무난해요", "safety_flag": False,
    }  # fmt: skip
    d.update(kw)
    return d


@pytest.mark.parametrize(
    ("text", "mood", "gap", "expect_mood", "expect_gap"),
    [
        ("너무더워", "MILD_OK", "COLDER_THAN_FORECAST", "HOT", "MATCHES_FORECAST"),
        ("너무 더워요", "BITING_COLD", "MUCH_COLDER_THAN_FORECAST", "HOT", "MATCHES_FORECAST"),
        ("덥고 습해요", "MILD_OK", "COLDER_THAN_FORECAST", "HUMID_STUFFY", "MATCHES_FORECAST"),
        ("낮에 진짜 쪄요", "UNCLEAR", "MATCHES_FORECAST", "HOT", "MATCHES_FORECAST"),
        ("안 더워요", "MILD_OK", "MATCHES_FORECAST", "MILD_OK", "MATCHES_FORECAST"),
        ("덥지 않아요", "CHILLY_WIND", "COLDER_THAN_FORECAST", "CHILLY_WIND", "COLDER_THAN_FORECAST"),
        ("곧 더워지겠네요", "MILD_OK", "MATCHES_FORECAST", "MILD_OK", "MATCHES_FORECAST"),
        ("춥고 덥고 오락가락", "MILD_OK", "MATCHES_FORECAST", "MILD_OK", "MATCHES_FORECAST"),
        ("추워 죽겠다", "HOT", "WARMER_OR_HUMIDER_THAN_FORECAST", "BITING_COLD", "MATCHES_FORECAST"),
        ("추워 죽겠다", "HUMID_STUFFY", "MATCHES_FORECAST", "BITING_COLD", "MATCHES_FORECAST"),
        ("안 추워요", "HOT", "WARMER_OR_HUMIDER_THAN_FORECAST", "UNCLEAR", "MATCHES_FORECAST"),  # 근거 없는 HOT
        ("안 더워요", "HUMID_STUFFY", "MATCHES_FORECAST", "MILD_OK", "MATCHES_FORECAST"),
        ("히터 때문에 사무실이 너무 더워요 밖은 추운데", "HUMID_STUFFY", "MATCHES_FORECAST", "HOT", "MATCHES_FORECAST"),
        ("ㅋㅋㅋㅋㅋ", "HUMID_STUFFY", "MATCHES_FORECAST", "UNCLEAR", "MATCHES_FORECAST"),
        ("비 와요 우산 필수", "HUMID_STUFFY", "MATCHES_FORECAST", "SUDDEN_RAIN", "UNEXPECTED_PRECIPITATION_OR_WIND"),
        ("비가 오는데 덥고 습해요", "HUMID_STUFFY", "MATCHES_FORECAST", "HUMID_STUFFY", "MATCHES_FORECAST"),
        ("오늘 왜이렇게 더움", "MILD_OK", "MATCHES_FORECAST", "HOT", "MATCHES_FORECAST"),
        ("너무 추워요", "UNCLEAR", "MATCHES_FORECAST", "BITING_COLD", "MATCHES_FORECAST"),
    ],
)  # fmt: skip
def test_mood_rules(text, mood, gap, expect_mood, expect_gap):
    data, _ = reconcile(out(weather_mood=mood, forecast_gap=gap), text)
    assert (data["weather_mood"], data["forecast_gap"]) == (expect_mood, expect_gap)


def test_summary_opposite_replaced():
    data, changes = reconcile(out(), "너무더워")
    assert data["summary_line"] == "더워요, 땀이 나는 중이에요"
    assert data["board_callout"] == "더위 주의 중"
    assert changes


def test_cold_report_hot_summary_replaced():
    data, _ = reconcile(
        out(weather_mood="HOT", forecast_gap="WARMER_OR_HUMIDER_THAN_FORECAST",
            summary_line="푹푹 쪄요", keywords=["더위"], board_callout="더위 주의"),
        "추워 죽겠다",
    )  # fmt: skip
    assert data["weather_mood"] == "BITING_COLD"
    assert "추워" in data["summary_line"]
    assert data["keywords"] == ["추위"]


def test_correct_output_untouched():
    good = out(weather_mood="HOT", forecast_gap="WARMER_OR_HUMIDER_THAN_FORECAST",
               summary_line="너무 더워요", board_callout="더위 주의")  # fmt: skip
    data, changes = reconcile(good, "너무더워")
    assert data == good and changes == []


def test_safety_flag_untouched():
    bad = out(safety_flag=True, weather_mood="UNCLEAR")
    assert reconcile(bad, "더워 죽겠네 씨X") == (bad, [])


class _Flipper:
    """kma_now에 끌려 제보를 뒤집은 모델 응답을 흉내 낸다."""

    async def generate(self, text, location_hint):
        return out()


async def test_run_harness_corrects_flip():
    r = await run_harness("너무더워", "", _Flipper())
    assert r.output.weather_mood == "HOT"
    assert r.output.forecast_gap == "MATCHES_FORECAST"
    assert "차가" not in r.output.summary_line


def test_humid_keyword_without_humid_text_dropped():
    data, _ = reconcile(out(weather_mood="BITING_COLD", keywords=["추위", "습함"],
                            summary_line="추워요", board_callout="따뜻하게"), "너무 추워요")  # fmt: skip
    assert data["keywords"] == ["추위"]
