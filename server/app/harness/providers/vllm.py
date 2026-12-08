"""vLLM(OpenAI 호환) 제공자. Structured Outputs(`response_format` json_schema) 사용."""

import json

import httpx

from app.harness.schema import load_schema

SYSTEM_PROMPT = """\
너는 서울 강남구 체감날씨 제보를 정리하는 도우미야. 제보(text)와 위치 힌트(location_hint)를 \
읽고 지정된 JSON 스키마에 맞춰서만 답해. JSON 외의 문장은 쓰지 마.

필드 규칙:
- region_code는 항상 "SEOUL_GANGNAM", region_label은 "강남구".
- weather_mood: BITING_COLD(살을 에는 추위), CHILLY_WIND(쌀쌀한 바람), MILD_OK(무난함), \
HUMID_STUFFY(후덥지근·습함), SUDDEN_RAIN(갑작스런 비), HEAVY_RAIN_WIND(폭우·강풍), \
SNOW_SLIPPERY(눈·빙판), UNCLEAR(판단 불가).
- forecast_gap: 예보 대비 체감 차이. MUCH_COLDER_THAN_FORECAST, COLDER_THAN_FORECAST, \
MATCHES_FORECAST, WARMER_OR_HUMIDER_THAN_FORECAST, UNEXPECTED_PRECIPITATION_OR_WIND.
- summary_line(45자 이하), board_callout(24자 이하): "~해요 / ~중" 형태의 간결하고 위트 있는 \
현장 중계 톤. 반말·비속어·공격적 표현은 순화해서 써.
- keywords: 핵심 단어 1~4개(각 10자 이하). gear_props: 필요한 소품 최대 3개, 없으면 ["NONE"].
- 전화번호, 동·호수 등 상세 주소, 실명 같은 개인 식별 정보는 어떤 필드에도 쓰지 마. \
입력의 "***"는 가려진 정보이니 그대로 옮기지 마.
- 날씨와 무관하거나 광고·도배·욕설·유해한 입력이면 safety_flag=true, weather_mood=UNCLEAR로 답해. \
그 외에는 false.
"""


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

    def _body(self, text: str, location_hint: str) -> dict:
        user = json.dumps({"location_hint": location_hint, "text": text}, ensure_ascii=False)
        return {
            "model": self._model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "max_tokens": 400,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "WeatherReportHarnessOutput", "schema": load_schema()},
            },
        }

    async def generate(self, text: str, location_hint: str) -> dict:
        body = self._body(text, location_hint)
        if self._client is not None:
            resp = await self._client.post(self._url, json=body, timeout=self._timeout)
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(self._url, json=body)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
        if not isinstance(data, dict):
            raise ValueError("vLLM 응답이 JSON 객체가 아닙니다")
        return data
