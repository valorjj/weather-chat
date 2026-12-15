"""vLLM 프롬프트·출력 변형 실험 (docs/15-experiments.md 실험 3·4, ADR-178). 측정 전용.

사용: cd server && uv run python scripts/vllm_experiment.py \
          --variant fs5 --phase conc --level 8 --total 24
      (--phase probe: 프로브 샘플 품질 / --phase dry: 호출 없이 요청 크기만)

`VllmProvider._body` 를 덮어써 변형 프롬프트·스키마만 바꾸고, 나머지(run_harness 후처리·검증·
LimitedProvider)는 운영과 같은 경로를 탄다. 주소·키·모델명은 출력하지 않는다.

변형(한 번에 한 변수):
  base    운영 그대로(기준선)
  fs5     few-shot 9 → 5개 (실험 3)
  fs5c    few-shot 5개 + 규칙 문장 압축 (실험 3)
  len     출력 길이 상한 지시를 시스템 프롬프트 끝에 추가 (실험 4)
  noreg   스키마에서 region_code·region_label 제외, 응답에 서버가 채워 넣음 (실험 4;
          운영 후처리가 어차피 두 값을 서버 값으로 덮어쓴다)
"""

import argparse
import asyncio
import json
import random
import statistics
import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from vllm_concurrency import SAMPLES, one, pct  # noqa: E402
from vllm_probe import print_summary, run_samples, summarize  # noqa: E402

from app.config import Settings  # noqa: E402
from app.harness.providers import LimitedProvider  # noqa: E402
from app.harness.providers.vllm import (  # noqa: E402
    FEW_SHOT,
    SYSTEM_PROMPT,
    VllmProvider,
    _user,
)
from app.harness.schema import load_schema  # noqa: E402

# 압축 규칙: 의미(필드 규칙·소품 근거·안전 규칙)는 그대로 두고 설명 문장만 줄였다.
COMPACT_SYSTEM = """\
너는 서울 강남구 체감날씨 제보 정리 도우미야. 제보(text)·위치 힌트(location_hint)를 읽고 \
JSON 스키마에 맞춘 JSON만 답해.

- region_code="SEOUL_GANGNAM", region_label="강남구".
- weather_mood: BITING_COLD(살을 에는 추위), CHILLY_WIND(쌀쌀한 바람), MILD_OK(무난), HOT(더움), \
HUMID_STUFFY(후덥지근·습함), SUDDEN_RAIN(갑작스런 비), HEAVY_RAIN_WIND(폭우·강풍), \
SNOW_SLIPPERY(눈·빙판), UNCLEAR(판단 불가). 덥다/쪄/땀 → HOT, 습하다·끈적·후덥지근 → HUMID_STUFFY.
- forecast_gap: 제보가 '예보보다 훨씬 춥다/덥다'처럼 비교를 직접 말할 때만 \
MUCH_COLDER_THAN_FORECAST / COLDER_THAN_FORECAST / WARMER_OR_HUMIDER_THAN_FORECAST, \
갑작스런 비·눈·강풍이면 UNEXPECTED_PRECIPITATION_OR_WIND, 그 외·예보 언급 없음은 MATCHES_FORECAST.
- summary_line(45자 이하)·board_callout(24자 이하): "~해요 / ~중" 형태의 간결하고 위트 있는 \
현장 중계 톤, 반말·비속어는 순화. keywords: 핵심 단어 1~4개(각 10자 이하).
- gear_props: 본문에 근거가 있을 때만(최대 3개), 없으면 ["NONE"]. 비→UMBRELLA, \
목·바람 추위→MUFFLER, 손 시림→GLOVES, 선선·일교차→LIGHT_JACKET, 혹한→HEAVY_COAT, \
미세먼지·황사·기침·콧물→MASK_OR_TISSUE. \
비·눈·더위·맑음에 장갑·코트, 추위·비에 마스크를 붙이지 마.
- 제보자의 체감이 최우선: 내용을 바꾸거나 반대로 해석하거나 없는 상황(실내·냉방 등)을 지어내지 마.
- 미세먼지·황사: 기온·바람·비 얘기가 없으면 MILD_OK + MASK_OR_TISSUE + keywords에 "미세먼지".
- 날씨 정보 없는 잡담: weather_mood=UNCLEAR, gear_props=["NONE"], safety_flag=false.
- 전화번호·상세 주소·실명 등 개인 식별 정보는 쓰지 마. 입력의 "***"는 가려진 정보이니 옮기지 마.
- 광고·도배·욕설·비속어·폭언·협박이면(욕설이 섞이면 날씨 얘기가 있어도) safety_flag=true, \
weather_mood=UNCLEAR, gear_props=["NONE"]. 그 외 false.
"""

LEN_LINE = (
    "- 출력은 최대한 짧게: summary_line은 20자 이하, board_callout은 12자 이하, "
    "keywords는 1~2개(각 6자 이하)만 써.\n"
)

# 5개: 더위(쪄요)·소나기·영하(장갑)·잡담·욕설. 빠지는 건 중복(더위 2개)·미세먼지·출근길.
FS5_IDX = [1, 4, 5, 6, 8]


class ExperimentProvider(VllmProvider):
    def __init__(self, variant: str, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.variant = variant

    def _body(self, text: str, location_hint: str, region=None) -> dict:
        v = self.variant
        system = COMPACT_SYSTEM if v == "fs5c" else SYSTEM_PROMPT
        if v == "len":
            system = SYSTEM_PROMPT + LEN_LINE
        shots = FEW_SHOT
        if v in ("fs5", "fs5c"):
            shots = [FEW_SHOT[i] for i in FS5_IDX]
        schema = load_schema()
        if v == "noreg":
            schema["required"] = [k for k in schema["required"] if not k.startswith("region_")]
            schema["properties"] = {
                k: s for k, s in schema["properties"].items() if not k.startswith("region_")
            }
            shots = [(u, _strip_region(a)) for u, a in shots]
            system = system.replace(
                '- region_code는 항상 "SEOUL_GANGNAM", region_label은 "강남구".\n', ""
            )
        messages = [{"role": "system", "content": system}]
        for u, a in shots:
            messages += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
        messages.append({"role": "user", "content": _user(text, location_hint)})
        return {
            "model": self._model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 400,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "WeatherReportHarnessOutput", "schema": schema},
            },
        }

    async def generate(self, text: str, location_hint: str, region=None) -> dict:
        data = await super().generate(text, location_hint, region)
        if self.variant == "noreg":  # 운영 후처리가 덮어쓰는 값이라 자리만 채운다
            data.setdefault("region_code", "SEOUL_GANGNAM")
            data.setdefault("region_label", "강남구")
        return data


def _strip_region(assistant_json: str) -> str:
    d = json.loads(assistant_json)
    d.pop("region_code", None)
    d.pop("region_label", None)
    return json.dumps(d, ensure_ascii=False)


def build(variant: str, s: Settings) -> ExperimentProvider:
    return ExperimentProvider(
        variant,
        base_url=s.VLLM_BASE_URL,
        model=s.VLLM_MODEL,
        timeout=s.VLLM_TIMEOUT_SECONDS,
    )


async def conc(variant: str, s: Settings, level: int, total: int) -> None:
    provider = LimitedProvider(
        build(variant, s), max_concurrency=s.VLLM_MAX_CONCURRENCY, max_queue=s.VLLM_MAX_QUEUE
    )
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    rounds = max(1, round(total / level))
    lat: list[float] = []
    fb = 0
    for _ in range(rounds):
        batch = random.sample(samples, min(level, len(samples)))
        batch += [random.choice(samples) for _ in range(level - len(batch))]
        res = await asyncio.gather(*(one(provider, x) for x in batch))
        lat += [r[0] for r in res]
        fb += sum(1 for r in res if r[1])
        await asyncio.sleep(2)
    print(
        f"[{variant}] 동시 {level} | {len(lat)}건 | p50 {statistics.median(lat):.0f} | "
        f"p95 {pct(lat, 0.95):.0f} | max {max(lat):.0f} | 폴백 {fb}/{len(lat)}"
    )


async def probe(variant: str, s: Settings, out: Path | None) -> None:
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    results = await run_samples(samples, build(variant, s))
    summary = summarize(results)
    print(f"[{variant}] 프로브 {len(samples)}건")
    print_summary(summary)
    for i, r in enumerate(results, 1):
        for f in r["expect_fails"]:
            print(f"  #{i} {r['text'][:14]} ↳ {f}")
        if not r["raw_valid"] or r["fallback"]:
            print(f"  #{i} {r['text'][:14]} ↳ raw={r['raw_valid']} fb={r['fallback']} {r['error']}")
    if out:
        out.write_text(
            json.dumps({"variant": variant, "summary": summary, "results": results},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )  # fmt: skip


def dry(variant: str, s: Settings) -> None:
    body = build(variant, s)._body("너무 더워요", "강남역")
    sys_chars = len(body["messages"][0]["content"])
    total_chars = sum(len(m["content"]) for m in body["messages"])
    print(
        f"[{variant}] messages={len(body['messages'])} system={sys_chars}자 "
        f"전체={total_chars}자 schema={len(json.dumps(body['response_format']))}자"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=["base", "fs5", "fs5c", "len", "noreg"])
    ap.add_argument("--phase", required=True, choices=["conc", "probe", "dry"])
    ap.add_argument("--level", type=int, default=1)
    ap.add_argument("--total", type=int, default=8)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    s = Settings(_env_file=SERVER_DIR / ".env", LLM_PROVIDER="vllm")
    if a.phase == "dry":
        dry(a.variant, s)
    elif a.phase == "conc":
        asyncio.run(conc(a.variant, s, a.level, a.total))
    else:
        asyncio.run(probe(a.variant, s, a.out))


if __name__ == "__main__":
    main()
