"""제보 API (docs/02-architecture.md §5.2 처리 순서)."""

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app.aggregator import RecentReport, _iso, build_board_snapshot
from app.harness.pipeline import run_harness
from app.harness.schema import WeatherReportHarnessOutput
from app.moderation.filter import is_allowed
from app.nickname import valid_input_nickname
from app.regions import DEFAULT_PLACE_ID, DEFAULT_REGION_CODE, Place, get_place, get_region

logger = logging.getLogger(__name__)
router = APIRouter()

_Str = StringConstraints(strip_whitespace=True)


class ReportRequest(BaseModel):
    nickname: Annotated[str, _Str, StringConstraints(min_length=1, max_length=10)]
    location_hint: Annotated[str, _Str, StringConstraints(max_length=30)] = ""
    text: Annotated[str, _Str, StringConstraints(min_length=1, max_length=120)]
    place_id: str | None = None  # 없으면 강남 광장(구버전 클라이언트 호환, ADR-080)


class ReportResponse(BaseModel):
    report_id: int
    result: WeatherReportHarnessOutput
    is_fallback: bool
    reward: dict | None = None  # 보상 소품(ADR-167). 열쇠가 없거나 정상 접수가 아니면 None


def _session_id(request: Request) -> str:
    raw = request.headers.get("x-session-id")
    try:
        return str(uuid.UUID(raw or ""))
    except ValueError:
        raise HTTPException(status_code=422, detail="invalid_session") from None


async def _call_harness(s, body: ReportRequest, place: Place):
    """하네스 호출부(한 곳, ADR-089). 강남 광장은 인자 없이 불러 옛 동작과 같다."""
    kma = s.kma_for(place.region)
    if place.region == DEFAULT_REGION_CODE:  # 강남 = 옛 동작 그대로(인자 없이)
        if place.id == DEFAULT_PLACE_ID:
            return await run_harness(body.text, body.location_hint, s.provider, kma)
        return await run_harness(
            body.text, body.location_hint, s.provider, kma, place_label=place.label
        )
    return await run_harness(
        body.text,
        body.location_hint,
        s.provider,
        kma,
        region=get_region(place.region),
        place_label=place.label,
    )


async def _broadcast_report(s, region: str, message: dict) -> None:
    """report_added 는 그 지역의 살아 있는 모든 방에. 지역 방송이 없는 브로드캐스터면 그대로."""
    by_region = getattr(s.broadcaster, "broadcast_region", None)
    if by_region is not None:
        await by_region(region, message)
    else:
        await s.broadcaster.broadcast(message)


@router.post("/api/reports", status_code=201)
async def post_report(body: ReportRequest, request: Request):
    s = request.app.state
    session_id = _session_id(request)

    place = get_place(body.place_id or DEFAULT_PLACE_ID)
    if place is None:  # 422 는 쿨다운을 소모하지 않는다
        raise HTTPException(status_code=422, detail="invalid_place")
    region = place.region

    if not valid_input_nickname(body.nickname):  # ADR-029: '#' 금지
        raise HTTPException(status_code=422, detail="invalid_nickname")
    display_nick = s.tagger.display_name(body.nickname, session_id)

    # 금칙어: 닉네임·본문·위치 힌트 (422 는 쿨다운을 소모하지 않는다)
    for field, value in (
        ("nickname", body.nickname),
        ("text", body.text),
        ("location_hint", body.location_hint),
    ):
        if not is_allowed(value):
            raise HTTPException(status_code=422, detail=f"banned_{field}")

    acquired, retry_after = await s.store.try_acquire_cooldown(session_id)
    if not acquired:
        return JSONResponse(
            status_code=429,
            content={"detail": "cooldown", "retry_after_seconds": retry_after},
        )

    if s.kma is not None:
        s.kma.touch(region)  # 제보가 온 지역의 기상청 격자를 수집 대상으로

    harness = await _call_harness(s, body, place)
    out = harness.output
    if harness.source != "llm":
        logger.info("제보 정리 경로: %s (mood=%s)", harness.source, out.weather_mood)
    now = s.clock()
    report_id = await s.repo.insert_report(
        session_id=session_id,
        nickname=display_nick,
        location_hint_masked=harness.masked_location,
        text_masked=harness.masked_text,
        # 정리 경로(llm|rules|fallback)는 result_json 안 _meta 에만 남긴다(응답·집계에는 안 나감)
        result={**out.model_dump(), "_meta": {"source": harness.source}},
        weather_mood=out.weather_mood,
        is_fallback=harness.is_fallback,
        safety_flag=out.safety_flag,
        created_at=now,
        region_code=region,
        place_id=place.id,
    )

    reward = None
    if not harness.is_fallback and not out.safety_flag:
        reward = await s.collection.reward(request, now, s.kma_for(region), out.weather_mood)
        await s.store.record_props(session_id, list(out.gear_props), now, region)
        await s.store.record_keywords(report_id, list(out.keywords), now, region)
        await s.store.record_mood(report_id, out.weather_mood, now, region)
        if out.weather_mood != "UNCLEAR":  # 분위기를 못 잡은 제보의 gap(MATCHES)은 의견이 아니다
            await s.store.record_gap(report_id, out.forecast_gap, now, region)
        board = await build_board_snapshot(
            s.store, s.repo, s.settings, now, s.kma_for(region), region
        )
        recent = RecentReport(
            report_id=report_id,
            nickname=display_nick,
            weather_mood=out.weather_mood,
            summary_line=out.summary_line,
            board_callout=out.board_callout,
            gear_props=list(out.gear_props),
            created_at=_iso(now),
        )
        try:
            await _broadcast_report(
                s,
                region,
                {
                    "type": "report_added",
                    "report": recent.model_dump(),
                    "board": board.model_dump(),
                },
            )
        except Exception:
            logger.exception("report_added 브로드캐스트 실패")

    return ReportResponse(
        report_id=report_id, result=out, is_fallback=harness.is_fallback, reward=reward
    )
