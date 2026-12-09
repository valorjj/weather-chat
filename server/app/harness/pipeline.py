"""하네스 파이프라인: 전처리 → 제공자 → 후처리 보정 → Pydantic 검증 → 실패 시 폴백."""

import logging
from dataclasses import dataclass

from pydantic import ValidationError

from app.harness.consistency import reconcile
from app.harness.gap import apply_gap
from app.harness.preprocess import mask_pii, normalize
from app.harness.providers.base import LLMHarnessProvider
from app.harness.providers.limited import ProviderBusy
from app.harness.schema import WeatherReportHarnessOutput, fallback_output
from app.kma.models import KmaSnapshot

logger = logging.getLogger(__name__)

MAX_TEXT_LEN = 120
MAX_LOCATION_LEN = 30
_LIMITS = {"region_label": 20, "summary_line": 45, "board_callout": 24}
_KEYWORD_MAX = 10


@dataclass(frozen=True)
class HarnessResult:
    output: WeatherReportHarnessOutput
    is_fallback: bool
    masked_text: str
    masked_location: str


def _clean(text: str, max_len: int) -> str:
    # 마스킹을 먼저 해서, 자르기로 전화번호 일부가 남는 일을 막는다.
    return normalize(mask_pii(normalize(text, 10_000)), max_len)


def postprocess(raw: dict) -> dict | None:
    """02-architecture.md §3 후처리 보정. 보정 불가(키워드 0개)면 None."""
    data = dict(raw)
    data["region_code"] = "SEOUL_GANGNAM"
    data["region_label"] = "강남구"
    for key in ("summary_line", "board_callout"):
        if isinstance(data.get(key), str):
            data[key] = data[key][: _LIMITS[key]]
    keywords = data.get("keywords")
    if isinstance(keywords, list):
        cleaned: list = []
        for kw in keywords:
            if isinstance(kw, str):
                kw = kw[:_KEYWORD_MAX].strip()
                if not kw:
                    continue
            if kw not in cleaned:
                cleaned.append(kw)
        if not cleaned:
            return None
        data["keywords"] = cleaned
    gear = data.get("gear_props")
    if isinstance(gear, list):
        deduped: list = []
        for g in gear:
            if g not in deduped:
                deduped.append(g)
        if len(deduped) > 1:
            deduped = [g for g in deduped if g != "NONE"]
        data["gear_props"] = deduped
    return data


async def run_harness(
    text: str,
    location_hint: str,
    provider: LLMHarnessProvider,
    kma: KmaSnapshot | None = None,
) -> HarnessResult:
    """kma: 최신 기상청 실황(없거나 stale이면 None). 제공자에는 넘기지 않고, 후처리에서
    forecast_gap 계산에만 쓴다(ADR-067)."""
    masked_text = _clean(text, MAX_TEXT_LEN)
    masked_location = _clean(location_hint, MAX_LOCATION_LEN)

    def fallback() -> HarnessResult:
        return HarnessResult(fallback_output(), True, masked_text, masked_location)

    if not masked_text:
        return fallback()
    try:
        raw = await provider.generate(masked_text, masked_location)
        if not isinstance(raw, dict):
            raise TypeError("제공자 응답이 dict가 아닙니다")
        data = postprocess(raw)
        if data is None:
            logger.warning("하네스 후처리: 유효한 keywords 없음 → 폴백")
            return fallback()
        data, changes = reconcile(data, masked_text)
        data, gap_note = apply_gap(data, kma, masked_text)
        if gap_note:
            changes.append(gap_note)
        if changes:
            logger.info("하네스 제보 일관성 보정: %s", ", ".join(changes))
        output = WeatherReportHarnessOutput.model_validate(data)
    except ValidationError as exc:
        logger.warning("하네스 스키마 검증 실패 → 폴백: %s", exc)
        return fallback()
    except ProviderBusy:
        logger.warning("하네스 대기열 가득 → 폴백")
        return fallback()
    except Exception:
        logger.exception("하네스 제공자 오류 → 폴백")
        return fallback()
    return HarnessResult(output, False, masked_text, masked_location)
