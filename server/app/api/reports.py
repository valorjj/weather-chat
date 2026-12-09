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

logger = logging.getLogger(__name__)
router = APIRouter()

_Str = StringConstraints(strip_whitespace=True)


class ReportRequest(BaseModel):
    nickname: Annotated[str, _Str, StringConstraints(min_length=1, max_length=10)]
    location_hint: Annotated[str, _Str, StringConstraints(max_length=30)] = ""
    text: Annotated[str, _Str, StringConstraints(min_length=1, max_length=120)]


class ReportResponse(BaseModel):
    report_id: int
    result: WeatherReportHarnessOutput
    is_fallback: bool


def _session_id(request: Request) -> str:
    raw = request.headers.get("x-session-id")
    try:
        return str(uuid.UUID(raw or ""))
    except ValueError:
        raise HTTPException(status_code=422, detail="invalid_session") from None


@router.post("/api/reports", status_code=201)
async def post_report(body: ReportRequest, request: Request):
    s = request.app.state
    session_id = _session_id(request)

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

    harness = await run_harness(
        body.text, body.location_hint, s.provider, s.kma.summary() if s.kma else None
    )
    out = harness.output
    now = s.clock()
    report_id = await s.repo.insert_report(
        session_id=session_id,
        nickname=display_nick,
        location_hint_masked=harness.masked_location,
        text_masked=harness.masked_text,
        result=out.model_dump(),
        weather_mood=out.weather_mood,
        is_fallback=harness.is_fallback,
        safety_flag=out.safety_flag,
        created_at=now,
    )

    if not harness.is_fallback and not out.safety_flag:
        await s.store.record_props(session_id, list(out.gear_props), now)
        await s.store.record_keywords(report_id, list(out.keywords), now)
        await s.store.record_mood(report_id, out.weather_mood, now)
        board = await build_board_snapshot(
            s.store, s.repo, s.settings, now, s.kma.current() if s.kma else None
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
            await s.broadcaster.broadcast(
                {
                    "type": "report_added",
                    "report": recent.model_dump(),
                    "board": board.model_dump(),
                }
            )
        except Exception:
            logger.exception("report_added 브로드캐스트 실패")

    return ReportResponse(report_id=report_id, result=out, is_fallback=harness.is_fallback)
