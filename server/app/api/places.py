"""입장 화면용 장소 요약 (docs/10-regions.md §2.4). 기상청 값은 싣지 않는다(호출량 보호)."""

from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.aggregator import _iso, dominant_mood_of
from app.regions import all_places, all_regions

router = APIRouter()


class PlaceCount(BaseModel):
    id: str
    player_count: int


class RegionMood(BaseModel):
    code: str
    dominant_mood: str
    player_count: int = 0


class PlacesSummary(BaseModel):
    generated_at: str
    places: list[PlaceCount]  # 사람이 있는 장소만, 인원 많은 순
    regions: list[RegionMood]  # 사람이 있거나 분위기가 있는 지역만


async def build_places_summary(s) -> PlacesSummary:
    now = s.clock()
    hub = s.hub
    counts = sorted(hub.place_player_counts().items(), key=lambda kv: (-kv[1], kv[0]))
    regions = []
    for r in all_regions():
        players = hub.region_player_count(r.code)
        mood, _ = dominant_mood_of(await s.store.mood_events(now, r.code))
        if players or mood != "UNCLEAR":
            regions.append(RegionMood(code=r.code, dominant_mood=mood, player_count=players))
    return PlacesSummary(
        generated_at=_iso(now),
        places=[PlaceCount(id=pid, player_count=n) for pid, n in counts],
        regions=regions,
    )


@router.get("/api/places/summary")
async def get_places_summary(request: Request) -> PlacesSummary:
    s = request.app.state
    ttl = s.settings.PLACES_SUMMARY_CACHE_SECONDS
    cached = getattr(s, "places_summary_cache", None)
    now = s.clock()
    if cached is not None and now - cached[0] < ttl:
        return cached[1]
    summary = await build_places_summary(s)
    s.places_summary_cache = (now, summary)
    return summary


class RegionInfo(BaseModel):
    code: str
    label: str
    group: str  # "seoul" | "gyeonggi"
    living_area: str | None = None
    # (위도, 경도): 클라이언트가 일출·일몰을 계산한다(ADR-101)
    center: tuple[float, float] | None = None


class PlaceInfo(BaseModel):
    id: str
    kind: str  # "gu" | "city" | "station" | "office"
    region: str
    label: str
    template: str = "station_cross"
    variant: int = 0
    # 이름판 데이터(text·en·노선·이전/다음 역). 클라이언트 placeSignInfoOf 가 읽는다(ADR-087·103)
    sign: dict[str, Any] | None = None
    # 검색 별칭(역만, 예 DDP·총신대입구)
    aliases: list[str] = []
    # 오피스 지구만(ADR-138). 다른 장소 응답에는 아예 싣지 않는다(exclude_unset)
    lat: float | None = None
    lon: float | None = None
    office_group: str | None = None


class PlacesList(BaseModel):
    regions: list[RegionInfo]
    places: list[PlaceInfo]


def _office_extra(p) -> dict:
    if not p.office_group:
        return {}
    return {"lat": p.lat, "lon": p.lon, "office_group": p.office_group}


@router.get("/api/places", response_model_exclude_unset=True)
async def get_places(response: Response) -> PlacesList:
    """고르기 화면용 정적 목록(격자 제외, 지역 중심 좌표는 시간대 계산용). 5분 캐시."""
    response.headers["Cache-Control"] = "public, max-age=300"
    return PlacesList(
        regions=[
            RegionInfo(
                code=r.code,
                label=r.label,
                group=r.group,
                living_area=r.living_area,
                center=r.center,
            )
            for r in all_regions()
        ],
        places=[
            PlaceInfo(
                id=p.id,
                kind=p.kind,
                region=p.region,
                label=p.label,
                template=p.template,
                variant=p.variant,
                sign=p.sign or None,
                aliases=list(p.aliases),
                **_office_extra(p),
            )
            for p in all_places()
        ],
    )
