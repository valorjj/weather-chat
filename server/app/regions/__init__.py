"""지역·장소 정적 표 로더 (읽기 전용). docs/10-regions.md §1.2, ADR-080.

표 원본은 `regions.json`(tools/build_regions.py가 생성). 이 모듈은 읽기만 한다.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

REGIONS_JSON = Path(__file__).with_name("regions.json")
DEFAULT_PLACE_ID = "gu-gangnam"
DEFAULT_REGION_CODE = "SEOUL_GANGNAM"


@dataclass(frozen=True)
class Region:
    code: str
    label: str
    group: str  # "seoul" | "gyeonggi"
    living_area: str | None
    nx: int
    ny: int
    center: tuple[float, float]
    kma_name: str = ""  # 기상청 공식 표의 2단계 행 이름(ADR-092)


@dataclass(frozen=True)
class Place:
    id: str
    kind: str  # "gu" | "city" | "station" | "office"
    region: str
    label: str
    template: str
    variant: int
    sign: dict[str, Any]
    aliases: tuple[str, ...] = ()  # 검색 별칭(역: 괄호 안 이름·옛 이름, 예 DDP·총신대입구)
    # 오피스 지구만(ADR-138): 대략 위경도('내 위치로' 계산용)와 그룹(core|it|media|gyeonggi)
    lat: float | None = None
    lon: float | None = None
    office_group: str | None = None


@dataclass(frozen=True)
class RegionTable:
    version: int
    regions: tuple[Region, ...]
    places: tuple[Place, ...]


@lru_cache(maxsize=1)
def load_table() -> RegionTable:
    raw = json.loads(REGIONS_JSON.read_text(encoding="utf-8"))
    regions = tuple(
        Region(
            code=r["code"],
            label=r["label"],
            group=r["group"],
            living_area=r.get("living_area"),
            nx=r["kma"]["nx"],
            ny=r["kma"]["ny"],
            center=(r["center"][0], r["center"][1]),
            kma_name=r["kma"].get("name", ""),
        )
        for r in raw["regions"]
    )
    places = tuple(
        Place(
            id=p["id"],
            kind=p["kind"],
            region=p["region"],
            label=p["label"],
            template=p["template"],
            variant=p["variant"],
            sign=p["sign"],
            aliases=tuple(p.get("aliases", ())),
            lat=p.get("lat"),
            lon=p.get("lon"),
            office_group=p.get("office_group"),
        )
        for p in raw["places"]
    )
    return RegionTable(version=raw["version"], regions=regions, places=places)


def get_region(code: str) -> Region | None:
    return next((r for r in load_table().regions if r.code == code), None)


def get_place(place_id: str) -> Place | None:
    return next((p for p in load_table().places if p.id == place_id), None)


def all_regions() -> tuple[Region, ...]:
    return load_table().regions


def all_places() -> tuple[Place, ...]:
    return load_table().places
