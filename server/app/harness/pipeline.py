"""하네스 파이프라인: 전처리 → 제공자 → 후처리 보정 → Pydantic 검증 → 실패 시 폴백."""

import logging
import time
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app import metrics
from app.harness.consistency import reconcile
from app.harness.gap import apply_gap
from app.harness.preprocess import mask_pii, normalize
from app.harness.providers.base import LLMHarnessProvider
from app.harness.providers.limited import ProviderBusy
from app.harness.providers.mock import rule_clean
from app.harness.schema import WeatherReportHarnessOutput, fallback_output
from app.kma.models import KmaSnapshot
from app.regions import DEFAULT_REGION_CODE, Region, get_region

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
    source: str = "llm"  # "llm" | "rules"(vLLM 불통 → 규칙 정리기 예비, ADR-096) | "fallback"
    reason: str = "ok"  # 지표 라벨: ok | empty_text | busy | timeout | http_error | connect_error |
    # bad_response | schema_invalid | postprocess | provider_error (source 가 llm 이 아닌 까닭)


def _clean(text: str, max_len: int) -> str:
    # 마스킹을 먼저 해서, 자르기로 전화번호 일부가 남는 일을 막는다.
    return normalize(mask_pii(normalize(text, 10_000)), max_len)


def postprocess(raw: dict, region: Region | None = None) -> dict | None:
    """02-architecture.md §3 후처리 보정. 보정 불가(키워드 0개)면 None.

    지역은 사용자가 고른 장소로 이미 정해져 있다. 모델용 스키마에는 지역 필드가 없고(ADR-188),
    여기서 서버가 고른 지역을 채운다. 모델이 혹시 지역 값을 내도 버리고 덮어쓴다.
    """
    region = region or _default_region()
    data = dict(raw)
    data["region_code"] = region.code
    data["region_label"] = region.label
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


def _default_region() -> Region:
    region = get_region(DEFAULT_REGION_CODE)
    assert region is not None
    return region


def _error_reason(exc: Exception) -> str:
    if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
        return "timeout"
    if isinstance(exc, httpx.HTTPStatusError):
        return "http_error"
    if isinstance(exc, httpx.TransportError):
        return "connect_error"
    if isinstance(exc, (ValueError, TypeError, KeyError, IndexError)):
        return "bad_response"  # JSON 파싱 실패·모양이 다른 응답
    return "provider_error"


async def run_harness(
    text: str,
    location_hint: str,
    provider: LLMHarnessProvider,
    kma: KmaSnapshot | None = None,
    region: Region | None = None,
    place_label: str = "",
    rules_backup_enabled: bool = True,
) -> HarnessResult:
    """_run_harness 를 감싸 요청 수·전체 지연 지표를 남긴다(Mock·vLLM 공통)."""
    started = time.perf_counter()
    try:
        result = await _run_harness(
            text, location_hint, provider, kma, region, place_label, rules_backup_enabled
        )
    except BaseException:  # 취소 포함: 지표는 남기되 예외는 그대로 전파
        metrics.HARNESS_SECONDS.observe(time.perf_counter() - started)
        metrics.REQUESTS.labels("error", "unhandled").inc()
        raise
    metrics.HARNESS_SECONDS.observe(time.perf_counter() - started)
    metrics.REQUESTS.labels(result.source, result.reason).inc()
    return result


async def _run_harness(
    text: str,
    location_hint: str,
    provider: LLMHarnessProvider,
    kma: KmaSnapshot | None = None,
    region: Region | None = None,
    place_label: str = "",
    rules_backup_enabled: bool = True,
) -> HarnessResult:
    """kma: 최신 기상청 실황(없거나 stale이면 None). 제공자에는 넘기지 않고, 후처리에서
    forecast_gap 계산에만 쓴다(ADR-067).

    region: 사용자가 고른 지역(없으면 강남구 — 기존 동작). place_label: 장소 이름. location_hint가
    비었을 때만 제공자에 넘기는 위치 힌트로 쓴다(저장용 masked_location은 사용자 입력 그대로)."""
    masked_text = _clean(text, MAX_TEXT_LEN)
    masked_location = _clean(location_hint, MAX_LOCATION_LEN)
    provider_hint = masked_location or _clean(place_label, MAX_LOCATION_LEN)
    region_ = region or _default_region()

    def fallback(reason: str) -> HarnessResult:
        return HarnessResult(
            fallback_output(region_.code), True, masked_text, masked_location, "fallback", reason
        )

    def finish(raw: dict, source: str, reason: str = "ok") -> HarnessResult | None:
        """후처리 → 일관성 보정 → gap → 검증. 보정 불가면 None."""
        data = postprocess(raw, region_)
        if data is None:
            return None
        data, changes = reconcile(data, masked_text)
        data, gap_note = apply_gap(data, kma, masked_text)
        if gap_note:
            changes.append(gap_note)
        if changes:
            logger.info("하네스 제보 일관성 보정: %s", ", ".join(changes))
        output = WeatherReportHarnessOutput.model_validate(data)
        return HarnessResult(output, False, masked_text, masked_location, source, reason)

    def rules_backup(reason: str) -> HarnessResult:  # reason: 지표 라벨(원인 코드)
        """vLLM 연결 실패·타임아웃·대기열 초과 시 규칙 정리기로 다시 정리(ADR-096)."""
        if not rules_backup_enabled:  # 실제 모델 점검(probe)은 예비 경로로 가리지 않는다
            return fallback(reason)
        try:
            raw = rule_clean(masked_text, region_)
            result = finish(raw, "rules", reason) if raw is not None else None
        except ValidationError:
            result = None
        if result is None or result.output.weather_mood == "UNCLEAR":
            logger.warning("하네스 %s → 규칙 정리기도 못 잡음 → 폴백", reason)
            return fallback(reason)
        logger.info("하네스 %s → 규칙 정리기로 정리함(%s)", reason, result.output.weather_mood)
        return result

    if not masked_text:
        return fallback("empty_text")
    try:
        # 지역이 지정됐을 때만 region 인자를 넘긴다(옛 제공자 시그니처 호환, 강남 기본 동작 불변).
        if region is None:
            raw = await provider.generate(masked_text, provider_hint)
        else:
            raw = await provider.generate(masked_text, provider_hint, region=region)
        if not isinstance(raw, dict):
            raise TypeError("제공자 응답이 dict가 아닙니다")
        result = finish(raw, "llm")
        if result is None:
            logger.warning("하네스 후처리: 유효한 keywords 없음 → 폴백")
            return fallback("postprocess")
        return result
    except ValidationError as exc:
        logger.warning("하네스 스키마 검증 실패 → 폴백: %s", exc)
        return fallback("schema_invalid")
    except ProviderBusy:
        return rules_backup("busy")
    except Exception as exc:
        logger.warning("하네스 제공자 오류(%s)", type(exc).__name__, exc_info=True)
        return rules_backup(_error_reason(exc))
