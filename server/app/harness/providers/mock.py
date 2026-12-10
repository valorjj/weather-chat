"""결정적 Mock 제공자 (오프라인 개발·테스트용). 같은 입력 → 같은 출력."""

from app.regions import DEFAULT_REGION_CODE, Region, get_region

# (weather_mood, forecast_gap, gear_props, (트리거, 정규 키워드) 쌍, 요약, 칼럼 문구) — 우선순위 순
# 키워드는 입력 단어(조사 포함)를 그대로 쓰지 않고 규칙별 정규 키워드만 낸다.
_RULES: list[tuple[str, str, list[str], tuple[tuple[str, str], ...], str, str]] = [
    (
        "SUDDEN_RAIN",
        "UNEXPECTED_PRECIPITATION_OR_WIND",
        ["UMBRELLA"],
        (("비", "비"), ("우산", "우산"), ("소나기", "소나기")),
        "갑자기 비가 내리는 중이에요",
        "우산 챙기세요",
    ),
    (
        "CHILLY_WIND",
        "COLDER_THAN_FORECAST",
        ["MUFFLER"],
        (("칼바람", "칼바람"), ("바람", "바람")),
        "바람이 매서운 중이에요",
        "바람 쌀쌀해요",
    ),
    (
        "BITING_COLD",
        "COLDER_THAN_FORECAST",
        ["GLOVES", "HEAVY_COAT"],
        (
            ("춥", "추위"),
            ("추워", "추위"),
            ("추운", "추위"),
            ("얼어", "추위"),
            ("시려", "추위"),
            ("장갑", "추위"),
        ),
        "손이 시릴 만큼 추워요",
        "단단히 입으세요",
    ),
    (
        "SNOW_SLIPPERY",
        "UNEXPECTED_PRECIPITATION_OR_WIND",
        ["NONE"],
        (("눈", "눈길"), ("미끄", "눈길")),
        "눈길이 미끄러운 중이에요",
        "미끄럼 조심해요",
    ),
    (
        "HUMID_STUFFY",
        "WARMER_OR_HUMIDER_THAN_FORECAST",
        ["NONE"],
        (("습", "후덥지근"), ("후덥", "후덥지근"), ("끈적", "후덥지근")),
        "후덥지근하고 습해요",
        "꿉꿉한 중이에요",
    ),
    (
        "HOT",
        "WARMER_OR_HUMIDER_THAN_FORECAST",
        ["NONE"],
        (("더워", "더위"), ("덥", "더위"), ("더운", "더위"), ("쪄", "더위"), ("땀", "땀")),
        "더워요, 땀이 나는 중이에요",
        "더위 주의 중",
    ),
]
_DEFAULT = ("MILD_OK", "MATCHES_FORECAST", ["NONE"], "무난한 날씨예요", "지내기 괜찮아요")


def rule_clean(text: str, region: Region | None = None) -> dict | None:
    """규칙으로 정리한다. 어떤 규칙도 못 잡으면 None (ADR-096 예비 경로는 이때 폴백 카드)."""
    region = region or get_region(DEFAULT_REGION_CODE)
    assert region is not None
    for r_mood, r_gap, r_gear, triggers, r_summary, r_callout in _RULES:
        if any(t in text for t, _ in triggers):
            return {
                "region_code": region.code,
                "region_label": region.label,
                "weather_mood": r_mood,
                "forecast_gap": r_gap,
                "summary_line": r_summary,
                "keywords": _canonical_keywords(text, triggers) or ["무난"],
                "gear_props": list(r_gear),
                "board_callout": r_callout,
                "safety_flag": False,
            }
    return None


class MockLLMProvider:
    async def generate(self, text: str, location_hint: str, region: Region | None = None) -> dict:
        region = region or get_region(DEFAULT_REGION_CODE)
        assert region is not None
        found = rule_clean(text, region)
        if found is not None:
            return found
        mood, gap, gear, summary, callout = _DEFAULT
        return {
            "region_code": region.code,
            "region_label": region.label,
            "weather_mood": mood,
            "forecast_gap": gap,
            "summary_line": summary,
            "keywords": ["무난"],
            "gear_props": list(gear),
            "board_callout": callout,
            "safety_flag": False,
        }


def _canonical_keywords(text: str, triggers: tuple[tuple[str, str], ...]) -> list[str]:
    """입력에 나타난 트리거에 대응하는 정규 키워드를 중복 없이 최대 4개 반환한다."""
    found: list[str] = []
    for trigger, canonical in triggers:
        if trigger in text and canonical not in found:
            found.append(canonical)
    return found[:4]
