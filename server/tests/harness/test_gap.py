import pytest

from app.harness.gap import apply_gap, compute_gap
from app.harness.pipeline import run_harness
from app.kma.models import KmaSnapshot

M, W, C, MC, U = (
    "MATCHES_FORECAST",
    "WARMER_OR_HUMIDER_THAN_FORECAST",
    "COLDER_THAN_FORECAST",
    "MUCH_COLDER_THAN_FORECAST",
    "UNEXPECTED_PRECIPITATION_OR_WIND",
)


def kma(feel: float | None = 10, precip: str = "NONE", stale: bool = False) -> KmaSnapshot:
    return KmaSnapshot(
        observed_at="2026-12-09T15:00:00+09:00", fetched_at="2026-12-09T06:10:00Z",
        temp_c=feel, feels_like_c=feel, precip=precip, stale=stale,
    )  # fmt: skip


# (분위기, 체감, 강수, 원문, 기대 gap) — 규칙 표 그대로
TABLE = [
    ("HOT", 7, "NONE", "너무더워", W),
    ("HOT", 24.9, "NONE", "더워요", W),
    ("HOT", 25, "NONE", "더워요", M),
    ("HOT", 36, "NONE", "더워 죽겠다", M),
    ("HUMID_STUFFY", 12, "NONE", "덥고 습해요", W),
    ("HUMID_STUFFY", 30, "NONE", "덥고 습해요", M),
    ("BITING_COLD", -14, "NONE", "너무 추워요", M),
    ("BITING_COLD", 8, "NONE", "추워요", M),
    ("BITING_COLD", 12, "NONE", "추워요", C),
    ("BITING_COLD", 17, "NONE", "추워요", C),
    ("BITING_COLD", 18, "NONE", "추워요", MC),
    ("CHILLY_WIND", 5, "NONE", "바람 쌀쌀해요", M),
    ("CHILLY_WIND", 14, "NONE", "바람 쌀쌀해요", C),
    ("BITING_COLD", 5, "NONE", "예보보다 추워요", C),
    ("BITING_COLD", 5, "NONE", "예보보다 훨씬 추워요", MC),
    ("BITING_COLD", 12, "NONE", "예보보다 추워요", MC),
    ("HOT", 30, "NONE", "예보보다 더워요", W),
    ("SUDDEN_RAIN", 14, "NONE", "비 와요", U),
    ("SUDDEN_RAIN", 14, "RAIN", "비 와요", M),
    ("SNOW_SLIPPERY", -2, "NONE", "눈 와요", U),
    ("SNOW_SLIPPERY", -2, "SNOW", "눈 와요", M),
    ("HEAVY_RAIN_WIND", 20, "SHOWER", "폭우예요", M),
    ("MILD_OK", 3, "NONE", "산책 좋아요", M),
    ("UNCLEAR", 33, "RAIN", "점심 뭐 먹지", M),
]


@pytest.mark.parametrize(("mood", "feel", "precip", "text", "expected"), TABLE)
def test_gap_table(mood, feel, precip, text, expected):
    assert compute_gap(mood, kma(feel, precip), text) == expected


def test_feel_falls_back_to_temp():
    k = kma(None)
    k = k.model_copy(update={"temp_c": 7})
    assert compute_gap("HOT", k) == W


@pytest.mark.parametrize("snap", [None, kma(7, stale=True), kma(None)])
def test_no_basis_keeps_model_gap(snap):
    data = {"weather_mood": "HOT", "forecast_gap": C, "safety_flag": False}
    assert apply_gap(data, snap, "더워요") == (data, None)


def test_safety_flag_untouched():
    data = {"weather_mood": "UNCLEAR", "forecast_gap": C, "safety_flag": True}
    assert apply_gap(data, kma(7), "x")[0] == data


class _Model:
    """실황을 모르는 모델: 항상 MILD_OK/COLDER로 틀린 gap을 낸다."""

    def __init__(self, mood="HOT", gap=C):
        self.mood, self.gap = mood, gap

    async def generate(self, text, location_hint):
        return {
            "region_code": "SEOUL_GANGNAM", "region_label": "강남구",
            "weather_mood": self.mood, "forecast_gap": self.gap,
            "summary_line": "더워요", "keywords": ["더위"], "gear_props": ["NONE"],
            "board_callout": "더위 주의", "safety_flag": False,
        }  # fmt: skip


async def test_run_harness_uses_server_gap(caplog):
    with caplog.at_level("INFO"):
        r = await run_harness("너무더워", "", _Model(), kma(7))
    assert (r.output.weather_mood, r.output.forecast_gap) == ("HOT", W)
    assert "gap" in caplog.text


async def test_run_harness_without_kma_keeps_model_gap():
    r = await run_harness("너무더워", "", _Model(gap=M))
    assert r.output.forecast_gap == M
