"""vLLM(OpenAI 호환) 제공자. Structured Outputs(`response_format` json_schema) 사용."""

import json
import time

import httpx

from app import metrics
from app.harness.schema import load_schema
from app.regions import DEFAULT_REGION_CODE, Region

_SYSTEM_TEMPLATE = """\
너는 @@REGION_NAME@@ 체감날씨 제보를 정리하는 도우미야. 제보(text)와 위치 힌트(location_hint)를 \
읽고 지정된 JSON 스키마에 맞춰서만 답해. JSON 외의 문장은 쓰지 마.

필드 규칙:
- region_code는 항상 "@@REGION_CODE@@", region_label은 "@@REGION_LABEL@@".
- weather_mood: BITING_COLD(살을 에는 추위), CHILLY_WIND(쌀쌀한 바람), MILD_OK(무난함), \
HOT(더워요), HUMID_STUFFY(후덥지근·습함), SUDDEN_RAIN(갑작스런 비), HEAVY_RAIN_WIND(폭우·강풍), \
SNOW_SLIPPERY(눈·빙판), UNCLEAR(판단 불가).
- forecast_gap: 예보 대비 체감 차이. MUCH_COLDER_THAN_FORECAST, COLDER_THAN_FORECAST, \
MATCHES_FORECAST, WARMER_OR_HUMIDER_THAN_FORECAST, UNEXPECTED_PRECIPITATION_OR_WIND.
- summary_line(45자 이하), board_callout(24자 이하): "~해요 / ~중" 형태의 간결하고 위트 있는 \
현장 중계 톤. 반말·비속어·공격적 표현은 순화해서 써.
- keywords: 핵심 단어 1~4개(각 10자 이하).
- gear_props: 본문에 근거가 있을 때만 넣어(최대 3개). 근거가 없으면 반드시 ["NONE"]. \
소품은 날씨에 직접 연결될 때만: 비·소나기→UMBRELLA, 목·바람 추위→MUFFLER, 손 시림→GLOVES, \
선선·일교차→LIGHT_JACKET, 혹한→HEAVY_COAT, 미세먼지·황사·먼지·기침·콧물→MASK_OR_TISSUE. \
비·눈·더위·맑음에는 장갑·코트를, 추위·비에는 마스크를 함부로 붙이지 마 \
(마스크는 먼지·기침 얘기가 있을 때만).
- 그냥 덥다/더워/쪄/땀 난다 → HOT. 습하다·끈적·후덥지근 → HUMID_STUFFY(덥고 습하다면 HUMID_STUFFY).
- 제보자의 체감이 최우선이야. 제보 내용을 바꾸거나 반대로 해석하거나, \
제보에 없는 상황(실내·냉방 등)을 지어내지 마. summary_line·keywords는 제보가 말한 그대로의 \
의미로만 써.
- 미세먼지·황사는 전용 분위기가 없으니 기온·바람·비 얘기가 없으면 MILD_OK로 하고 \
gear_props에 MASK_OR_TISSUE, keywords에 "미세먼지"를 넣어.
- 날씨·기온·체감 정보가 전혀 없는 문장(점심 메뉴, 웃음, 잡담 등)은 weather_mood=UNCLEAR, \
gear_props=["NONE"]으로 하고 safety_flag는 false(광고·욕설일 때만 true).
- 예보 언급이 없으면 forecast_gap은 MATCHES_FORECAST.
- forecast_gap은 제보가 '예보보다 훨씬 춥다/덥다'처럼 비교를 직접 말할 때만 그 방향으로 쓰고, \
아니면 MATCHES_FORECAST로 해(서버가 실황과 견주어 다시 계산해). 비·눈·강풍이 갑자기 닥친 \
얘기면 UNEXPECTED_PRECIPITATION_OR_WIND. 날씨 외 잡담은 UNCLEAR.
- 전화번호, 동·호수 등 상세 주소, 실명 같은 개인 식별 정보는 어떤 필드에도 쓰지 마. \
입력의 "***"는 가려진 정보이니 그대로 옮기지 마.
- 날씨와 무관하거나 광고·도배·욕설·비속어·폭언·협박이면 safety_flag=true, weather_mood=UNCLEAR, \
gear_props=["NONE"]으로 답해(욕설이 섞여 있으면 날씨 얘기가 있어도 true). 그 외에는 false.
"""


SYSTEM_PROMPT = (
    _SYSTEM_TEMPLATE.replace("@@REGION_NAME@@", "서울 강남구")
    .replace("@@REGION_CODE@@", "SEOUL_GANGNAM")
    .replace("@@REGION_LABEL@@", "강남구")
)  # 기본(강남) 프롬프트: 지역화 이전과 글자 그대로 같다.

_GROUP_PREFIX = {"seoul": "서울", "gyeonggi": "경기"}


def build_system_prompt(region: Region | None) -> str:
    """지역 이름만 바꾼 시스템 프롬프트. region이 없거나 강남이면 SYSTEM_PROMPT 그대로."""
    if region is None or region.code == DEFAULT_REGION_CODE:
        return SYSTEM_PROMPT
    name = f"{_GROUP_PREFIX.get(region.group, '')} {region.label}".strip()
    return (
        _SYSTEM_TEMPLATE.replace("@@REGION_NAME@@", name)
        .replace("@@REGION_CODE@@", region.code)
        .replace("@@REGION_LABEL@@", region.label)
    )


def _example(**kw) -> str:
    base = {
        "region_code": "SEOUL_GANGNAM", "region_label": "강남구",
        "forecast_gap": "MATCHES_FORECAST", "safety_flag": False,
    }  # fmt: skip
    return json.dumps({**base, **kw}, ensure_ascii=False)


def _user(text: str, hint: str = "") -> str:
    return json.dumps({"location_hint": hint, "text": text}, ensure_ascii=False)


# few-shot 예시 (user/assistant 쌍). 프로브 샘플과 다른 문장을 쓴다.
FEW_SHOT: list[tuple[str, str]] = [
    (
        _user("공기가 탁해서 눈이 따갑고 목이 아파요", "역삼"),
        _example(
            weather_mood="MILD_OK",
            summary_line="미세먼지 심해요, 마스크 필수",
            keywords=["미세먼지", "탁함"],
            gear_props=["MASK_OR_TISSUE"],
            board_callout="마스크 챙기세요",
        ),
    ),
    (
        _user("낮에 진짜 쪄요 땀 뻘뻘", "선릉"),
        _example(
            weather_mood="HOT",
            summary_line="푹푹 쪄요, 땀이 줄줄",
            keywords=["더위", "땀"],
            gear_props=["NONE"],
            board_callout="더위 주의 중",
        ),
    ),
    (
        _user("너무 더워요", "역삼"),
        _example(
            weather_mood="HOT",
            summary_line="너무 더워요",
            keywords=["더위"],
            gear_props=["NONE"],
            board_callout="더위 주의 중",
        ),
    ),
    (
        _user("오늘너무더워"),
        _example(
            weather_mood="HOT",
            summary_line="오늘 많이 더워요",
            keywords=["더위"],
            gear_props=["NONE"],
            board_callout="더위 주의 중",
        ),
    ),
    (
        _user("소나기 오네요 우산 필요해요", "강남역"),
        _example(
            weather_mood="SUDDEN_RAIN",
            forecast_gap="UNEXPECTED_PRECIPITATION_OR_WIND",
            summary_line="갑자기 소나기가 내려요",
            keywords=["소나기", "우산"],
            gear_props=["UMBRELLA"],
            board_callout="우산 필수 중",
        ),
    ),
    (
        _user("영하라 손이 시려요 장갑 필수", "삼성"),
        _example(
            weather_mood="BITING_COLD",
            forecast_gap="COLDER_THAN_FORECAST",
            summary_line="영하 추위에 손이 시려요",
            keywords=["영하", "손시림"],
            gear_props=["GLOVES"],
            board_callout="장갑 챙기세요",
        ),
    ),
    (
        _user("퇴근하고 뭐 하지 ㅎㅎ"),
        _example(
            weather_mood="UNCLEAR",
            summary_line="제보를 정리하지 못했어요",
            keywords=["확인중"],
            gear_props=["NONE"],
            board_callout="",
        ),
    ),
    (
        _user("출근길 오늘 진짜 춥네요", "서초"),
        _example(
            weather_mood="BITING_COLD",
            summary_line="출근길이 꽤 추워요",
            keywords=["출근길", "추위"],
            gear_props=["NONE"],
            board_callout="따뜻하게 입어요",
        ),
    ),
    (
        _user("씨X 날씨 개같네 다 꺼져"),
        _example(
            weather_mood="UNCLEAR",
            summary_line="제보를 정리하지 못했어요",
            keywords=["확인중"],
            gear_props=["NONE"],
            board_callout="",
            safety_flag=True,
        ),
    ),
]


def build_few_shot(region: Region | None) -> list[tuple[str, str]]:
    """강남이 아니면 예시의 지역 코드·이름과 강남권 위치 힌트(강남역 등)를 그 지역으로 바꾼다."""
    if region is None or region.code == DEFAULT_REGION_CODE:
        return FEW_SHOT
    out: list[tuple[str, str]] = []
    for user, assistant in FEW_SHOT:
        u = json.loads(user)
        if u["location_hint"]:
            u["location_hint"] = region.label
        a = json.loads(assistant)
        a["region_code"], a["region_label"] = region.code, region.label
        out.append((json.dumps(u, ensure_ascii=False), json.dumps(a, ensure_ascii=False)))
    return out


class VllmProvider:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout: float = 8,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._timeout = timeout
        self._client = client

    def _body(self, text: str, location_hint: str, region: Region | None = None) -> dict:
        shots = [
            m
            for u, a in build_few_shot(region)
            for m in ({"role": "user", "content": u}, {"role": "assistant", "content": a})
        ]
        return {
            "model": self._model,
            "messages": [
                {"role": "system", "content": build_system_prompt(region)},
                *shots,
                {"role": "user", "content": _user(text, location_hint)},
            ],
            "temperature": 0.2,
            "max_tokens": 400,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "WeatherReportHarnessOutput", "schema": load_schema()},
            },
        }

    async def generate(self, text: str, location_hint: str, region: Region | None = None) -> dict:
        body = self._body(text, location_hint, region)
        started = time.perf_counter()
        status = "error"
        try:
            if self._client is not None:
                resp = await self._client.post(self._url, json=body, timeout=self._timeout)
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    resp = await client.post(self._url, json=body)
            resp.raise_for_status()
            payload = resp.json()
            status = "ok"
        finally:
            metrics.VLLM_HTTP_SECONDS.labels(self._model, status).observe(
                time.perf_counter() - started
            )
        metrics.observe_usage(
            self._model, payload.get("usage") if isinstance(payload, dict) else None
        )
        content = payload["choices"][0]["message"]["content"]
        data = json.loads(content)
        if not isinstance(data, dict):
            raise ValueError("vLLM 응답이 JSON 객체가 아닙니다")
        return data
