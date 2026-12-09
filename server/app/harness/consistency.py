"""제보 원문 ↔ 모델 출력 일관성 보정 (ADR-063).

모델이 kma_now(기상청 실황)에 끌려 제보를 뒤집는 경우(예: 한겨울 실황 + "너무 더워" → MILD_OK·
COLDER·"실내가 차가워요")를 어휘 기반으로 되돌린다. 뚜렷한 더위/추위 표현이 한쪽만 있을 때만 손댄다.
"""

import re

# 뚜렷한 더위/추위 표현. '더워지'·'추워지' 같은 변화 예고는 제외(lookahead).
_HEAT = re.compile(r"더워(?!지|질)|더웠|더운|더움|덥(?!지)|무더|찜통|쪄|땀")
_COLD = re.compile(r"추워(?!지|질)|추웠|추운|춥|시려|시린|얼어")
_HUMID = re.compile(r"습|끈적|후덥|후텁|꿉꿉|눅눅|찜통")
# 더위/습함의 느슨한 어휘(부정·변화 무시). 이게 하나도 없는데 HOT/HUMID_STUFFY면 근거 없는 분위기.
_WARM_LOOSE = re.compile(
    r"더|덥|쪄|땀|폭염|열대야|무덥|뜨거|푹푹|후끈|숨막|숨 막|습|끈적|후텁|꿉꿉|눅눅|찜"
)
_RAIN = re.compile(r"비가|비 ?와|비 ?오|비 ?내|소나기|우산|장마|폭우")
_HUMID_KW = re.compile(r"습|후덥|후텁|끈적|꿉꿉|눅눅")
# 부정: '안 더워', '덥지 않', '하나도 안 추워' 등. 앞 6자 안의 안/못, 뒤 6자 안의 '않/못/아니'.
_NEG_BEFORE = re.compile(r"[안못]\s*$")
_NEG_AFTER = re.compile(r"^[^\s]{0,3}\s*(?:않|못|아니)")

_COLD_MOODS = {"BITING_COLD", "CHILLY_WIND", "MILD_OK", "UNCLEAR"}
_WARM_MOODS = {"HOT", "HUMID_STUFFY"}
_COLDER_GAPS = {"MUCH_COLDER_THAN_FORECAST", "COLDER_THAN_FORECAST"}
_COLD_WORDS = re.compile(r"추위|차가|차갑|추워|춥|추운|시려|시린|얼어|쌀쌀|한파")
_HOT_WORDS = re.compile(r"더위|더워|덥|더운|쪄|찜통|땀|무더|후덥|후텁")

# 분위기 → (summary_line, board_callout) 안전한 기본 문구
_DEFAULTS = {
    "HOT": ("더워요, 땀이 나는 중이에요", "더위 주의 중"),
    "HUMID_STUFFY": ("후덥지근하고 습해요", "꿉꿉한 중이에요"),
    "BITING_COLD": ("손이 시릴 만큼 추워요", "단단히 입으세요"),
}
_COLD_GEAR = {"GLOVES", "HEAVY_COAT", "MUFFLER"}


def _clear(pattern: re.Pattern[str], text: str) -> bool:
    """부정 표현에 걸리지 않은 뚜렷한 매치가 하나라도 있으면 True."""
    for m in pattern.finditer(text):
        before = text[max(0, m.start() - 6) : m.start()]
        after = text[m.end() : m.end() + 8]
        if _NEG_BEFORE.search(before) or _NEG_AFTER.search(after):
            continue
        return True
    return False


def _ground(data: dict, text: str) -> tuple[dict, list[str]]:
    """기상청 요약·프롬프트 주입 등으로 제보에 없는 분위기·키워드가 새어 든 경우를 걷어 낸다."""
    out, changes = dict(data), []
    mood = out.get("weather_mood")
    if mood in _WARM_MOODS and not _WARM_LOOSE.search(text):
        # 더위 어휘가 전혀 없다: 비 얘기면 비로, 아니면 판단 불가(제보 없음) 카드로
        if _RAIN.search(text):
            out.update(weather_mood="SUDDEN_RAIN", forecast_gap="UNEXPECTED_PRECIPITATION_OR_WIND")
            out.update(summary_line="갑자기 비가 내리는 중이에요", board_callout="우산 챙기세요")
            out["gear_props"] = ["UMBRELLA"]
        else:
            out.update(weather_mood="UNCLEAR", forecast_gap="MATCHES_FORECAST")
            out.update(summary_line="제보를 정리하지 못했어요", board_callout="")
            out.update(keywords=["확인중"], gear_props=["NONE"])
        changes.append(f"근거 없는 {mood}→{out['weather_mood']}")
    elif mood == "HUMID_STUFFY" and _RAIN.search(text) and not _HUMID.search(text):
        out.update(weather_mood="SUDDEN_RAIN", forecast_gap="UNEXPECTED_PRECIPITATION_OR_WIND")
        out.update(summary_line="갑자기 비가 내리는 중이에요", board_callout="우산 챙기세요")
        changes.append("비 제보 HUMID_STUFFY→SUDDEN_RAIN")
    elif mood == "HUMID_STUFFY" and not _HUMID.search(text) and _clear(_HEAT, text):
        # '습하다' 말이 없는 그냥 더위는 HOT (추위 표현이 섞여 있어도)
        out.update(weather_mood="HOT", summary_line=_DEFAULTS["HOT"][0])
        out.update(board_callout=_DEFAULTS["HOT"][1])
        changes.append("습함 근거 없음 HUMID_STUFFY→HOT")
    elif (
        mood in _WARM_MOODS
        and _WARM_LOOSE.search(text)
        and not _clear(_HEAT, text)
        and not _HUMID.search(text)
    ):
        # 더위 어휘는 있지만 전부 부정('안 더워요')·변화 예고: 더위 분위기가 아니다
        out.update(weather_mood="MILD_OK", forecast_gap="MATCHES_FORECAST")
        out.update(summary_line="무난한 날씨예요", board_callout="지내기 괜찮아요")
        changes.append(f"더위 부정 {mood}→MILD_OK")
    kws = out.get("keywords")
    if isinstance(kws, list) and not _HUMID.search(text):
        kept = [k for k in kws if not (isinstance(k, str) and _HUMID_KW.search(k))]
        if kept != kws:
            out["keywords"] = kept or ["무난"]
            changes.append("keywords에서 근거 없는 습함 제거")
    return out, changes


def reconcile(data: dict, text: str) -> tuple[dict, list[str]]:
    """보정한 사본과 변경 내역(로그용 문자열 목록)을 돌려준다. 보정할 게 없으면 목록이 비어 있다."""
    if data.get("safety_flag") is True or not text:
        return data, []
    heat, cold = _clear(_HEAT, text), _clear(_COLD, text)
    if heat == cold:  # 둘 다 없거나 둘 다 있으면(애매): 제보 어휘 근거 점검만 한다
        return _ground(data, text)

    out = dict(data)
    changes: list[str] = []
    mood, gap = out.get("weather_mood"), out.get("forecast_gap")

    if heat:
        if mood in _COLD_MOODS:
            out["weather_mood"] = "HUMID_STUFFY" if _HUMID.search(text) else "HOT"
            changes.append(f"mood {mood}→{out['weather_mood']}")
        if gap in _COLDER_GAPS:
            out["forecast_gap"] = "MATCHES_FORECAST"
            changes.append(f"gap {gap}→MATCHES_FORECAST")
        if "weather_mood" in out and out["weather_mood"] != mood:
            gear = [g for g in out.get("gear_props") or [] if g not in _COLD_GEAR]
            out["gear_props"] = gear or ["NONE"]
        opposite = _COLD_WORDS
    else:
        if mood in _WARM_MOODS | _COLD_MOODS - {"BITING_COLD", "CHILLY_WIND"}:
            out["weather_mood"] = "BITING_COLD"
            changes.append(f"mood {mood}→BITING_COLD")
        if gap == "WARMER_OR_HUMIDER_THAN_FORECAST" and mood in _WARM_MOODS:
            out["forecast_gap"] = "MATCHES_FORECAST"
            changes.append("gap WARMER→MATCHES_FORECAST")
        opposite = _HOT_WORDS

    mood_changed = out.get("weather_mood") != mood
    summary, callout = str(out.get("summary_line", "")), str(out.get("board_callout", ""))
    if mood_changed or opposite.search(summary) or opposite.search(callout):
        default = _DEFAULTS.get(out.get("weather_mood", ""))
        if default and (mood_changed or opposite.search(summary)):
            out["summary_line"] = default[0]
            changes.append("summary 교체")
        if default and (mood_changed or opposite.search(callout)):
            out["board_callout"] = default[1]
            changes.append("callout 교체")
    kws = out.get("keywords")
    if isinstance(kws, list) and any(isinstance(k, str) and opposite.search(k) for k in kws):
        kept = [k for k in kws if not (isinstance(k, str) and opposite.search(k))]
        out["keywords"] = kept or ["더위" if heat else "추위"]
        changes.append("keywords 정리")
    out, more = _ground(out, text)
    return out, changes + more
