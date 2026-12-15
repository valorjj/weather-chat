"""제보 보상 소품·수집첩 API (ADR-165 C, ADR-167).

수집첩은 브라우저가 가진 보이지 않는 열쇠(`X-Collection-Key`, 서버에는 해시로만 저장)로 찾는다.
개인정보는 받지 않는다. 열쇠·옮기기 코드·IP 는 로그에 남기지 않는다.
"""

import logging
import random

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.feedback import _Windows
from app.config import Settings
from app.store.collection_repo import CollectionRepo
from app.trinkets import (
    BY_KEY,
    CATALOG,
    DONE_MESSAGE,
    Hasher,
    kst_day,
    normalize_code,
    pick,
    public_dict,
    valid_key,
    weather_tags,
)

logger = logging.getLogger(__name__)
router = APIRouter()

KEY_HEADER = "x-collection-key"
REDEEM_WINDOW = 600
HOUR = 3600


class CollectionService:
    def __init__(
        self,
        settings: Settings,
        repo: CollectionRepo,
        secret: bytes,
        rng: random.Random | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.hasher = Hasher(secret)
        self.rng = rng or random.Random()
        self.fails = _Windows()  # 틀린 옮기기 코드 시도
        self.makes = _Windows()  # 옮기기 코드 만들기

    def who(self, request: Request) -> str:
        ip = request.headers.get("cf-connecting-ip") or (
            request.client.host if request.client else ""
        )
        return self.hasher.ip(ip)

    def key_hash(self, request: Request, *, strict: bool = True) -> str | None:
        """헤더의 열쇠 해시. 헤더가 없으면 None. 형식이 틀리면 strict 는 422, 아니면 None."""
        raw = request.headers.get(KEY_HEADER)
        if raw is None or raw == "":
            return None
        if not valid_key(raw):
            if strict:
                raise HTTPException(status_code=422, detail="invalid_collection_key")
            return None
        return self.hasher.key(raw)

    async def view(self, request: Request, now: int) -> dict:
        day = kst_day(now)
        data = await self.repo.view(self.key_hash(request), day)
        items = data["items"] if data else {}
        return {
            "catalog": [public_dict(t) for t in CATALOG],
            "owned": items,
            "owned_count": len(items),
            "total": len(CATALOG),
            "granted_today": data["granted_today"] if data else 0,
            "daily_limit": self.settings.TRINKET_DAILY_LIMIT,
        }

    def identify(self, request: Request) -> tuple[str | None, str]:
        """제보 보상용 (열쇠 해시, 접속 해시). 둘 다 해시라 작업 큐에 실어도 원문이 남지 않는다.
        열쇠가 없거나 형식이 틀리면 열쇠 해시는 None(제보는 이미 접수됐으므로 거절하지 않는다)."""
        return self.key_hash(request, strict=False), self.who(request)

    async def reward(
        self, key_hash: str | None, who: str, now: int, region_kma, mood: str
    ) -> dict | None:
        """정상 접수된 제보 1건의 보상. 열쇠가 없으면 None(구버전). 실패해도 제보는 성공.

        request 없이 부를 수 있다(워커, ADR-175): key_hash·who 는 `identify` 결과."""
        if key_hash is None:
            return None
        ctx = weather_tags(now, region_kma, mood)
        s = self.settings
        try:
            res = await self.repo.grant(
                key_hash,
                who,
                kst_day(now),
                now,
                s.TRINKET_DAILY_LIMIT,
                s.TRINKET_DAILY_LIMIT_PER_IP,
                lambda owned: pick(self.rng, owned, ctx),
            )
        except Exception:
            logger.exception("소품 지급 실패")
            return None
        out = {
            "status": res["status"],
            "granted_today": res["granted_today"],
            "daily_limit": s.TRINKET_DAILY_LIMIT,
            "owned_count": res["owned_count"],
            "total": len(CATALOG),
        }
        if res["status"] == "granted":
            out["trinket"] = public_dict(BY_KEY[res["trinket"]])
            out["is_new"] = res["is_new"]
        else:
            out["message"] = DONE_MESSAGE
        return out

    async def owns(self, key: object, trinket: object) -> bool:
        """WS 들고 다니기용 소유 확인. 형식이 틀리거나 모르는 소품은 False."""
        if not valid_key(key) or not isinstance(trinket, str) or trinket not in BY_KEY:
            return False
        return await self.repo.owns(self.hasher.key(key), trinket)


def _svc(request: Request) -> CollectionService:
    return request.app.state.collection


def _too_many(detail: str, wait: int) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": detail, "retry_after_seconds": wait},
        headers={"Retry-After": str(wait)},
    )


@router.get("/api/collection")
async def get_collection(request: Request) -> dict:
    return await _svc(request).view(request, request.app.state.clock())


async def _code(request: Request, reissue: bool):
    svc, now = _svc(request), request.app.state.clock()
    key_hash = svc.key_hash(request)
    if key_hash is None:
        raise HTTPException(status_code=422, detail="collection_key_required")
    if reissue:  # 새 코드 받기는 접속당 시간당 상한
        who = f"make:{svc.who(request)}"
        wait = svc.makes.retry_after(
            who, now, ((HOUR, svc.settings.TRINKET_TRANSFER_MAKES_PER_IP_HOUR),)
        )
        if wait:
            return _too_many("rate_limited", wait)
    code = await svc.repo.my_code(
        key_hash, svc.hasher.derive_code, svc.hasher.code, reissue=reissue
    )
    if code is None:
        raise HTTPException(status_code=404, detail="no_collection")
    if reissue:
        svc.makes.record(who, now)
    return {"code": code}


@router.get("/api/collection/code")
async def get_my_code(request: Request):
    """내 코드(수집첩 탭에 항상 보임). 수집첩이 없으면 404."""
    return await _code(request, False)


@router.post("/api/collection/code/new")
async def new_my_code(request: Request):
    """새 코드 받기: 옛 코드는 바로 쓸 수 없게 된다."""
    return await _code(request, True)


class RedeemIn(BaseModel):
    code: str
    key: str  # 이 브라우저가 새로 만든 열쇠(서버가 새 열쇠를 만들어 주지 않는다)


@router.post("/api/collection/redeem")
async def redeem(body: RedeemIn, request: Request):
    svc, now = _svc(request), request.app.state.clock()
    if not valid_key(body.key):
        raise HTTPException(status_code=422, detail="invalid_collection_key")
    s = svc.settings
    who = f"redeem:{svc.who(request)}"
    wait = max(
        svc.fails.retry_after(who, now, ((REDEEM_WINDOW, s.TRINKET_REDEEM_FAILS_PER_IP),)),
        svc.fails.retry_after("redeem:*", now, ((HOUR, s.TRINKET_REDEEM_FAILS_GLOBAL),)),
    )
    if wait:  # 잠긴 동안은 맞는 코드여도 확인하지 않는다
        return _too_many("too_many_attempts", wait)
    code = normalize_code(body.code)
    result = "invalid"
    if code is not None:
        result = await svc.repo.redeem(svc.hasher.code(code), svc.hasher.key(body.key), now)
    if result == "ok":
        return {"ok": True}
    if result == "key_in_use":
        raise HTTPException(status_code=409, detail="key_in_use")
    svc.fails.record(who, now)  # 형식 오류도 시도로 센다
    svc.fails.record("redeem:*", now)
    raise HTTPException(status_code=404, detail="invalid_code")
