"""제보 API (docs/02-architecture.md §5.2 처리 순서)."""

import logging
import time
import uuid
from dataclasses import replace
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app import metrics
from app.aggregator import build_board_snapshot
from app.harness.providers.limited import BusyProvider
from app.harness.schema import WeatherReportHarnessOutput
from app.moderation.filter import is_allowed
from app.nickname import valid_input_nickname
from app.regions import DEFAULT_PLACE_ID, get_place
from app.reportflow import ReportJob, clean_location, clean_text, process_report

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


class ReportAccepted(BaseModel):
    """202: 큐에 접수됨(ADR-175). 결과는 WS `report_result` 또는 폴링으로 온다."""

    job_id: str
    position: int  # 미처리 작업 중 내 순번(1 = 다음 차례)


def _session_id(request: Request) -> str:
    raw = request.headers.get("x-session-id")
    try:
        return str(uuid.UUID(raw or ""))
    except ValueError:
        raise HTTPException(status_code=422, detail="invalid_session") from None


async def _broadcast_report(s, region: str, message: dict) -> None:
    """report_added 는 그 지역의 살아 있는 모든 방에. 지역 방송이 없는 브로드캐스터면 그대로."""
    by_region = getattr(s.broadcaster, "broadcast_region", None)
    if by_region is not None:
        await by_region(region, message)
    else:
        await s.broadcaster.broadcast(message)


async def announce_report(s, region: str, recent: dict) -> None:
    """정상 접수된 제보를 그 지역 방들에 `report_added` 로 알린다(현황판 포함)."""
    board = await build_board_snapshot(
        s.store, s.repo, s.settings, s.clock(), s.kma_for(region), region
    )
    try:
        await _broadcast_report(
            s, region, {"type": "report_added", "report": recent, "board": board.model_dump()}
        )
    except Exception:
        logger.exception("report_added 브로드캐스트 실패")


async def handle_result_event(s, event: dict) -> None:
    """워커 결과(wc:events)를 제보자 WS 에 report_result, 지역 방들에 report_added 로."""
    hub = getattr(s, "hub", None)
    if event.get("status") == "failed":
        message = {"type": "report_result", "job_id": event["job_id"], "error": "failed"}
    else:
        message = {
            "type": "report_result",
            "job_id": event["job_id"],
            "result": event["result"],
            "is_fallback": event["is_fallback"],
            "reward": event.get("reward"),
            "report_id": event["report_id"],
        }
    if hub is not None:
        await hub.send_to_session(event["session_id"], message)
    if event.get("status") != "failed" and event.get("recent"):
        await announce_report(s, event["region"], event["recent"])


async def _enqueue_or_inline(s, job: ReportJob) -> tuple[str, str, int]:
    """(경로, job_id, 순번). 경로: async | inline_busy | inline_no_worker(Redis 오류 포함)."""
    q = getattr(s, "jobs", None)
    if q is None:
        return "inline_no_worker", "", 0
    try:
        if not await q.worker_alive():
            return "inline_no_worker", "", 0
        depth = await q.depth()
        metrics.QUEUE_DEPTH.set(depth)
        if depth >= s.settings.REPORT_QUEUE_LIMIT:  # 역압: 큐에 안 넣고 웹이 바로 규칙 정리기로
            return "inline_busy", "", 0
        job_id = uuid.uuid4().hex
        data = replace(job, job_id=job_id).to_dict(int(time.time() * 1000))
        position = await q.enqueue(job_id, job.session_id, data)
        metrics.QUEUE_DEPTH.set(position)
        return "async", job_id, position
    except Exception:
        logger.warning("제보 큐 사용 불가 — 웹이 직접 처리", exc_info=True)
        return "inline_no_worker", "", 0


@router.post("/api/reports", status_code=201, responses={202: {"model": ReportAccepted}})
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

    key_hash, who = s.collection.identify(request)
    job = ReportJob(
        session_id=session_id,
        nickname=display_nick,
        place_id=place.id,
        # 마스킹은 웹에서 먼저(큐·Redis 에는 원문 금지). 하네스 안의 마스킹은 같은 함수라 멱등
        text=clean_text(body.text),
        location=clean_location(body.location_hint),
        key_hash=key_hash,
        who=who,
        kma=s.kma_for(region),
    )

    route, job_id, position = await _enqueue_or_inline(s, job)
    metrics.REPORT_PATH.labels(route).inc()
    if route == "async":  # 큐에 들어감: 정리는 워커가, 결과는 WS·폴링으로
        return JSONResponse(
            status_code=202, content=ReportAccepted(job_id=job_id, position=position).model_dump()
        )

    payload = await process_report(
        s, job, provider=BusyProvider() if route == "inline_busy" else None
    )
    if payload["recent"] is not None:
        await announce_report(s, region, payload["recent"])
    return ReportResponse(
        report_id=payload["report_id"],
        result=WeatherReportHarnessOutput.model_validate(payload["result"]),
        is_fallback=payload["is_fallback"],
        reward=payload["reward"],
    )


@router.get("/api/reports/jobs/{job_id}")
async def get_report_job(job_id: str, request: Request):
    """비동기 제보 결과 폴링(WS 알림을 놓친 경우). 본인 세션만 — 아니면 404."""
    s = request.app.state
    session_id = _session_id(request)
    q = getattr(s, "jobs", None)
    state = None
    if q is not None and len(job_id) == 32 and job_id.isalnum():
        try:
            state = await q.get_state(job_id)
        except Exception:
            logger.warning("제보 작업 조회 실패", exc_info=True)
            raise HTTPException(status_code=503, detail="queue_unavailable") from None
    if state is None or state["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="job_not_found")
    status = state["status"]
    if status == "done":
        p = state["payload"]
        return {
            "status": "done",
            "report_id": p["report_id"],
            "result": p["result"],
            "is_fallback": p["is_fallback"],
            "reward": p["reward"],
        }
    return {"status": "failed" if status == "failed" else "pending"}
