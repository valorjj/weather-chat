"""결정적 Mock 제공자 (오프라인 개발·테스트용). 같은 입력 → 같은 출력."""

import re

# (weather_mood, forecast_gap, gear_props, 트리거 단어, 요약, 칼럼 문구) — 우선순위 순
_RULES: list[tuple[str, str, list[str], tuple[str, ...], str, str]] = [
    (
        "SUDDEN_RAIN",
        "UNEXPECTED_PRECIPITATION_OR_WIND",
        ["UMBRELLA"],
        ("비", "우산", "소나기"),
        "갑자기 비가 내리는 중이에요",
        "우산 챙기세요",
    ),
    (
        "CHILLY_WIND",
        "COLDER_THAN_FORECAST",
        ["MUFFLER"],
        ("칼바람", "바람"),
        "바람이 매서운 중이에요",
        "바람 쌀쌀해요",
    ),
    (
        "BITING_COLD",
        "COLDER_THAN_FORECAST",
        ["GLOVES", "HEAVY_COAT"],
        ("춥", "얼어"),
        "손이 시릴 만큼 추워요",
        "단단히 입으세요",
    ),
    (
        "SNOW_SLIPPERY",
        "UNEXPECTED_PRECIPITATION_OR_WIND",
        ["NONE"],
        ("눈", "미끄"),
        "눈길이 미끄러운 중이에요",
        "미끄럼 조심해요",
    ),
    (
        "HUMID_STUFFY",
        "WARMER_OR_HUMIDER_THAN_FORECAST",
        ["NONE"],
        ("습", "덥", "후덥"),
        "후덥지근하고 습해요",
        "꿉꿉한 중이에요",
    ),
]
_DEFAULT = ("MILD_OK", "MATCHES_FORECAST", ["NONE"], "무난한 날씨예요", "지내기 괜찮아요")


class MockLLMProvider:
    async def generate(self, text: str, location_hint: str) -> dict:
        mood, gap, gear, summary, callout = _DEFAULT
        keywords: list[str] = []
        for r_mood, r_gap, r_gear, triggers, r_summary, r_callout in _RULES:
            if any(t in text for t in triggers):
                mood, gap, gear, summary, callout = r_mood, r_gap, r_gear, r_summary, r_callout
                keywords = _extract_keywords(text, triggers)
                break
        return {
            "region_code": "SEOUL_GANGNAM",
            "region_label": "강남구",
            "weather_mood": mood,
            "forecast_gap": gap,
            "summary_line": summary,
            "keywords": keywords or ["무난"],
            "gear_props": list(gear),
            "board_callout": callout,
            "safety_flag": False,
        }


def _extract_keywords(text: str, triggers: tuple[str, ...]) -> list[str]:
    """트리거를 포함한 입력 단어를 최대 4개(각 10자 이하) 뽑는다."""
    found: list[str] = []
    for token in re.split(r"[^0-9A-Za-z가-힣]+", text):
        if token and any(t in token for t in triggers):
            word = token[:10]
            if word not in found:
                found.append(word)
    return found[:4]
