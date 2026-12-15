"""제보 한 건의 처리 본체: 하네스 → 저장 → 보상 → 집계 (ADR-175).

웹(동기 경로)과 제보 워커(비동기 경로)가 같은 함수를 쓴다. 방송은 하지 않는다 — 결과(payload)에
`recent`(방송할 한 줄 요약)를 담아 돌려주면 웹이 현황판을 계산해 방송한다.

재처리(워커가 죽었다 다시 뜬 경우)에 중복 저장·중복 보상이 없도록 단계마다 체크포인트를 남긴다:
  저장(report_id 가 job_id 로 멱등) → 'saved' → 보상 → 'rewarded' → 집계(zadd 라 멱등)
"""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.aggregator import RecentReport, _iso
from app.harness.pipeline import MAX_LOCATION_LEN, MAX_TEXT_LEN, _clean, run_harness
from app.kma.models import KmaSnapshot
from app.regions import DEFAULT_PLACE_ID, DEFAULT_REGION_CODE, Place, get_place, get_region

logger = logging.getLogger(__name__)

Checkpoint = Callable[[str, dict], Awaitable[None]]


@dataclass(frozen=True)
class ReportJob:
    """제보 한 건의 입력. 본문·위치는 이미 마스킹된 값만 담는다(Redis 에 원문 금지)."""

    session_id: str
    nickname: str  # 표시용(#태그 포함)
    place_id: str
    text: str  # 마스킹 완료
    location: str  # 마스킹 완료
    key_hash: str | None  # 수집첩 열쇠 해시(원문 아님)
    who: str  # 접속(IP) 해시(원문 아님)
    kma: KmaSnapshot | None = None
    job_id: str | None = None  # 비동기 경로에서만

    def to_dict(self, enqueued_ms: int) -> dict:
        return {
            "job_id": self.job_id,
            "session_id": self.session_id,
            "nickname": self.nickname,
            "place_id": self.place_id,
            "text": self.text,
            "location": self.location,
            "key_hash": self.key_hash,
            "who": self.who,
            "kma": self.kma.model_dump() if self.kma is not None else None,
            "enqueued_ms": enqueued_ms,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ReportJob":
        kma = d.get("kma")
        return cls(
            session_id=d["session_id"],
            nickname=d["nickname"],
            place_id=d["place_id"],
            text=d["text"],
            location=d["location"],
            key_hash=d.get("key_hash"),
            who=d["who"],
            kma=KmaSnapshot.model_validate(kma) if kma else None,
            job_id=d["job_id"],
        )


def clean_text(text: str) -> str:
    """웹에서 먼저 하는 마스킹(전화번호·주소). 하네스 안의 마스킹과 같은 함수라 두 번 해도 같다."""
    return _clean(text, MAX_TEXT_LEN)


def clean_location(text: str) -> str:
    return _clean(text, MAX_LOCATION_LEN)


async def _call_harness(provider, job: ReportJob, place: Place):
    """하네스 호출부(한 곳, ADR-089). 강남 광장은 인자 없이 불러 옛 동작과 같다."""
    if place.region == DEFAULT_REGION_CODE:  # 강남 = 옛 동작 그대로(인자 없이)
        if place.id == DEFAULT_PLACE_ID:
            return await run_harness(job.text, job.location, provider, job.kma)
        return await run_harness(job.text, job.location, provider, job.kma, place_label=place.label)
    return await run_harness(
        job.text,
        job.location,
        provider,
        job.kma,
        region=get_region(place.region),
        place_label=place.label,
    )


async def process_report(
    s,
    job: ReportJob,
    *,
    provider=None,
    resume: dict | None = None,
    checkpoint: Checkpoint | None = None,
) -> dict:
    """처리 결과 payload 를 돌려준다.

    s: repo·store·collection·provider·settings·clock 을 가진 객체(웹 app.state 또는 워커 묶음).
    resume: 이전 시도가 남긴 payload(`saved`/`rewarded` 단계). 있으면 하네스·저장을 다시 안 한다.
    payload: report_id·result·is_fallback·reward·region·session_id·recent(방송할 때만).
    """
    place = get_place(job.place_id)
    if place is None:  # 큐에 넣기 전에 검사했으므로 일반적으로 없다
        raise ValueError("invalid_place")
    region = place.region
    stage = (resume or {}).get("stage")

    if stage in ("saved", "rewarded"):
        payload = dict(resume["payload"])
        now = payload["created_at"]
    else:
        harness = await _call_harness(provider or s.provider, job, place)
        out = harness.output
        if harness.source != "llm":
            logger.info("제보 정리 경로: %s (mood=%s)", harness.source, out.weather_mood)
        now = s.clock()
        report_id = await s.repo.insert_report(
            session_id=job.session_id,
            nickname=job.nickname,
            location_hint_masked=harness.masked_location,
            text_masked=harness.masked_text,
            # 정리 경로(llm|rules|fallback)는 result_json 안 _meta 에만 남긴다
            result={**out.model_dump(), "_meta": {"source": harness.source}},
            weather_mood=out.weather_mood,
            is_fallback=harness.is_fallback,
            safety_flag=out.safety_flag,
            created_at=now,
            region_code=region,
            place_id=place.id,
            job_id=job.job_id,
        )
        payload = {
            "report_id": report_id,
            "result": out.model_dump(),
            "is_fallback": harness.is_fallback,
            "reward": None,
            "region": region,
            "session_id": job.session_id,
            "created_at": now,
            "recent": None,
        }
        if not harness.is_fallback and not out.safety_flag:
            payload["recent"] = RecentReport(
                report_id=report_id,
                nickname=job.nickname,
                weather_mood=out.weather_mood,
                summary_line=out.summary_line,
                board_callout=out.board_callout,
                gear_props=list(out.gear_props),
                created_at=_iso(now),
            ).model_dump()
        if checkpoint is not None:
            await checkpoint("saved", payload)

    if payload["recent"] is not None:  # 정상 접수만 보상·집계
        out_ = payload["result"]
        report_id = payload["report_id"]
        if stage != "rewarded":
            payload["reward"] = await s.collection.reward(
                job.key_hash, job.who, now, job.kma, out_["weather_mood"]
            )
            if checkpoint is not None:
                await checkpoint("rewarded", payload)
        await s.store.record_props(job.session_id, list(out_["gear_props"]), now, region)
        await s.store.record_keywords(report_id, list(out_["keywords"]), now, region)
        await s.store.record_mood(report_id, out_["weather_mood"], now, region)
        if out_["weather_mood"] != "UNCLEAR":  # 분위기 못 잡은 제보의 gap 은 의견이 아니다
            await s.store.record_gap(report_id, out_["forecast_gap"], now, region)
    return payload
