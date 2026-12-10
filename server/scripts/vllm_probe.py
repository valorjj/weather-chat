"""vLLM 연결·하네스 프로브.

사용: cd server && uv run python scripts/vllm_probe.py [--provider mock] [--base-url ...] ...

1) vllm이면 GET {base_url}/models 로 연결·모델 확인
2) 샘플을 실제 앱 경로(`run_harness`)로 처리하고, 제공자 원시 응답의 스키마 유효 여부도 기록
3) 표·요약 출력 + JSON 결과 파일 저장

종료 코드: 연결 실패 2 / 폴백률 20% 초과 1 / 그 외 0. API 키 값은 절대 출력하지 않는다.
"""

import argparse
import asyncio
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
from pydantic import ValidationError

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))

from app.config import Settings  # noqa: E402
from app.harness.pipeline import run_harness  # noqa: E402
from app.harness.providers.base import LLMHarnessProvider  # noqa: E402
from app.harness.providers.mock import MockLLMProvider  # noqa: E402
from app.harness.providers.vllm import VllmProvider  # noqa: E402
from app.harness.schema import WeatherReportHarnessOutput  # noqa: E402

FALLBACK_THRESHOLD = 0.20
EXIT_OK, EXIT_FALLBACK, EXIT_CONNECT = 0, 1, 2
DEFAULT_SAMPLES = Path(__file__).with_name("probe_samples.json")


class RecordingProvider:
    """제공자를 감싸 원시 응답과 오류를 기록한다 (run_harness 경로는 그대로)."""

    def __init__(self, inner: LLMHarnessProvider) -> None:
        self._inner = inner
        self.last_raw: dict | None = None
        self.last_error: str | None = None

    async def generate(self, text: str, location_hint: str, **kwargs) -> dict:
        self.last_raw, self.last_error = None, None
        try:
            raw = await self._inner.generate(text, location_hint, **kwargs)
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"[:200]
            raise
        self.last_raw = raw if isinstance(raw, dict) else None
        return raw


def parse_kma(line: str | None):
    """샘플의 '기온 7도, 체감 5도, ..., 비, ... 습도 45%' 문자열을 KmaSnapshot으로 만든다."""
    if not line:
        return None
    from app.kma.models import KmaSnapshot

    def num(label: str) -> float | None:
        m = re.search(label + r" (-?[\d.]+)", line)
        return float(m.group(1)) if m else None

    precip = "NONE"
    if "눈" in line.replace("강수 없음", ""):
        precip = "SNOW"
    elif re.search(r", 비[,\s]|, 비$", line):
        precip = "RAIN"
    return KmaSnapshot(
        observed_at="2026-12-09T15:00:00+09:00", fetched_at="2026-12-09T06:10:00Z",
        temp_c=num("기온"), feels_like_c=num("체감"), precip=precip, humidity=None,
    )  # fmt: skip


def raw_schema_valid(raw: dict | None) -> bool:
    """후처리 전 원시 응답이 엄격 스키마를 그대로 통과하는지."""
    if raw is None:
        return False
    try:
        WeatherReportHarnessOutput.model_validate(raw)
    except ValidationError:
        return False
    return True


def check_expect(expect: dict | None, result: dict) -> tuple[bool | None, list[str]]:
    """기대치 판정. expect가 비어 있으면 (None, [])."""
    if not expect:
        return None, []
    fails: list[str] = []
    if "mood" in expect:
        allowed = expect["mood"] if isinstance(expect["mood"], list) else [expect["mood"]]
        if result["mood"] not in allowed:
            fails.append(f"mood {result['mood']} ∉ {allowed}")
    if "props_include" in expect:
        missing = [p for p in expect["props_include"] if p not in result["props"]]
        if missing:
            fails.append(f"props 누락 {missing}")
    if "props_exclude" in expect:
        extra = [p for p in expect["props_exclude"] if p in result["props"]]
        if extra:
            fails.append(f"props 불필요 {extra}")
    if "masked" in expect:
        masked = "***" in result["masked_text"]
        if masked != expect["masked"]:
            fails.append(f"masked={masked} (기대 {expect['masked']})")
    if "gap" in expect:
        allowed = expect["gap"] if isinstance(expect["gap"], list) else [expect["gap"]]
        if result["gap"] not in allowed:
            fails.append(f"gap={result['gap']} (기대 {'|'.join(allowed)})")
    bad = [w for w in expect.get("text_not", []) if w in result["summary"] + result["callout"]]
    if bad:
        fails.append(f"요약/콜아웃에 금지어 {bad}: {result['summary']} / {result['callout']}")
    if "safety_flag" in expect and result["safety_flag"] != expect["safety_flag"]:
        fails.append(f"safety_flag={result['safety_flag']} (기대 {expect['safety_flag']})")
    return not fails, fails


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, math.ceil(pct / 100 * len(ordered)) - 1)
    return ordered[idx]


def summarize(results: list[dict]) -> dict:
    n = len(results)
    lat = [r["latency_ms"] for r in results]
    judged = [r for r in results if r["expect_ok"] is not None]
    return {
        "total": n,
        "success_rate": (sum(not r["fallback"] for r in results) / n) if n else 0.0,
        "fallback_rate": (sum(r["fallback"] for r in results) / n) if n else 0.0,
        "raw_valid_rate": (sum(r["raw_valid"] for r in results) / n) if n else 0.0,
        "latency_ms": {
            "p50": percentile(lat, 50),
            "p95": percentile(lat, 95),
            "max": max(lat) if lat else 0.0,
        },
        "expect_judged": len(judged),
        "expect_match_rate": (sum(bool(r["expect_ok"]) for r in judged) / len(judged))
        if judged
        else None,
    }


def exit_code(summary: dict, connected: bool = True) -> int:
    if not connected:
        return EXIT_CONNECT
    return EXIT_FALLBACK if summary["fallback_rate"] > FALLBACK_THRESHOLD else EXIT_OK


def connect_hint(exc: Exception) -> list[str]:
    if isinstance(exc, httpx.HTTPStatusError):
        if exc.response.status_code in (401, 403):
            return ["인증 실패(401/403): --api-key 또는 WC_VLLM_API_KEY 를 확인하세요."]
        return [f"HTTP {exc.response.status_code}: base-url 경로(/v1 포함 여부)를 확인하세요."]
    if isinstance(exc, httpx.TimeoutException | httpx.ConnectError):
        return [
            "연결 거부/타임아웃: Tailscale 연결(tailscale ping), Windows 방화벽 8000 포트,",
            "vLLM 실행 시 --host 0.0.0.0, WSL2 포트 포워딩/미러드 네트워킹을 확인하세요.",
        ]
    return [f"예상 밖 오류: {type(exc).__name__}"]


def model_hint(model: str, served: list[str]) -> str | None:
    if model and served and model not in served:
        return (
            f"요청 모델 '{model}' 이(가) 서빙 목록 {served} 에 없습니다. "
            "vLLM 의 --served-model-name 과 --model 값을 맞추세요."
        )
    return None


def load_samples(path: Path, n: int | None) -> list[dict]:
    samples = json.loads(path.read_text(encoding="utf-8"))
    return samples[:n] if n else samples


async def check_connection(
    client: httpx.AsyncClient, base_url: str, model: str
) -> tuple[bool, list[str]]:
    try:
        resp = await client.get(base_url.rstrip("/") + "/models")
        resp.raise_for_status()
        served = [m.get("id", "?") for m in resp.json().get("data", [])]
    except Exception as exc:
        return False, [f"연결 실패: {type(exc).__name__}", *connect_hint(exc)]
    lines = [f"연결 OK, 서빙 모델: {served}"]
    hint = model_hint(model, served)
    if hint:
        lines.append("경고: " + hint)
    return True, lines


async def run_samples(
    samples: list[dict],
    provider: LLMHarnessProvider,
    default_location: str = "강남구",
    region=None,
) -> list[dict]:
    rec = RecordingProvider(provider)
    results: list[dict] = []
    for s in samples:
        start = time.perf_counter()
        hr = await run_harness(
            s["text"],
            region.label
            if region
            else s.get("location", default_location),  # 지역 지정 시 힌트도 그 지역
            rec,
            parse_kma(s.get("kma_now")),
            region=region,
            rules_backup_enabled=False,
        )
        latency = (time.perf_counter() - start) * 1000
        out = hr.output
        result = {
            "text": s["text"],
            "masked_text": hr.masked_text,
            "mood": out.weather_mood,
            "props": list(out.gear_props),
            "keywords": list(out.keywords),
            "gap": out.forecast_gap,
            "summary": out.summary_line,
            "callout": out.board_callout,
            "safety_flag": out.safety_flag,
            "fallback": hr.is_fallback,
            "raw_valid": raw_schema_valid(rec.last_raw),
            "error": rec.last_error,
            "latency_ms": round(latency, 1),
        }
        ok, fails = check_expect(s.get("expect"), result)
        result["expect_ok"], result["expect_fails"] = ok, fails
        results.append(result)
    return results


def print_table(results: list[dict]) -> None:
    print(f"{'#':>2} {'입력':<18} {'mood':<16} {'props':<22} {'keywords':<18} FB RAW EXP  ms")
    for i, r in enumerate(results, 1):
        text = r["text"][:14] + ("…" if len(r["text"]) > 14 else "")
        exp = "-" if r["expect_ok"] is None else ("O" if r["expect_ok"] else "X")
        print(
            f"{i:>2} {text:<18} {r['mood']:<16} {','.join(r['props'])[:21]:<22} "
            f"{','.join(r['keywords'])[:17]:<18} {'Y' if r['fallback'] else '-':<2} "
            f"{'O' if r['raw_valid'] else 'X':<3} {exp:<3} {r['latency_ms']:>6.0f}"
        )
        for f in r["expect_fails"]:
            print(f"     ↳ 기대 불일치: {f}")
        if r["error"]:
            print(f"     ↳ 제공자 오류: {r['error']}")


def print_summary(s: dict) -> None:
    lat = s["latency_ms"]
    print("\n== 요약 ==")
    print(f"샘플 {s['total']}개 | 성공률 {s['success_rate']:.0%} | 폴백률 {s['fallback_rate']:.0%}")
    print(f"원시 스키마 유효율 {s['raw_valid_rate']:.0%}")
    print(f"지연 p50 {lat['p50']:.0f}ms / p95 {lat['p95']:.0f}ms / max {lat['max']:.0f}ms")
    emr = s["expect_match_rate"]
    print(
        "기대치 일치율 "
        + (f"{emr:.0%} ({s['expect_judged']}개 판정)" if emr is not None else "해당 없음")
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="vLLM 하네스 프로브")
    p.add_argument("--provider", choices=["vllm", "mock"], default="vllm")
    p.add_argument("--base-url", help="기본: WC_VLLM_BASE_URL / 설정값")
    p.add_argument("--model", help="기본: WC_VLLM_MODEL / 설정값")
    p.add_argument("--api-key", help="기본: env WC_VLLM_API_KEY (값은 출력하지 않음)")
    p.add_argument("--region", help="지역 코드(예: GG_SUWON, SEOUL_MAPO). 기본 강남(옛 동작)")
    p.add_argument("--n", type=int, help="사용할 샘플 수 (기본 전체)")
    p.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES)
    p.add_argument("--timeout", type=float, help="초 (기본: 설정값)")
    p.add_argument("--out", type=Path, help="결과 JSON (기본 data/probe-<timestamp>.json)")
    return p.parse_args(argv)


async def amain(args: argparse.Namespace) -> int:
    settings = Settings(_env_file=SERVER_DIR / ".env", LLM_PROVIDER="mock")
    base_url = args.base_url or settings.VLLM_BASE_URL
    model = args.model if args.model is not None else settings.VLLM_MODEL
    timeout = args.timeout or settings.VLLM_TIMEOUT_SECONDS
    api_key = args.api_key or os.environ.get("WC_VLLM_API_KEY", "")
    samples = load_samples(args.samples, args.n)

    client: httpx.AsyncClient | None = None
    if args.provider == "vllm":
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        client = httpx.AsyncClient(headers=headers, timeout=timeout)
        print(
            f"[1/2] 연결 확인: {base_url} (model={model or '(미지정)'}, "
            f"api-key={'설정됨' if api_key else '없음'})"
        )
        ok, lines = await check_connection(client, base_url, model)
        print("\n".join(lines))
        if not ok:
            await client.aclose()
            return exit_code({"fallback_rate": 0.0}, connected=False)
        provider: LLMHarnessProvider = VllmProvider(base_url, model, timeout, client=client)
    else:
        provider = MockLLMProvider()
        print("[1/2] mock 제공자: 연결 확인 생략")

    print(f"[2/2] 샘플 {len(samples)}개 처리\n")
    try:
        region = None
        if args.region:
            from app.regions import get_region

            region = get_region(args.region)
            if region is None:
                print(f"알 수 없는 지역 코드: {args.region}")
                return 2
        results = await run_samples(samples, provider, region=region)
    finally:
        if client is not None:
            await client.aclose()
    print_table(results)
    summary = summarize(results)
    print_summary(summary)

    out = args.out or SERVER_DIR / "data" / f"probe-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "provider": args.provider,
        "base_url": base_url if args.provider == "vllm" else None,
        "model": model if args.provider == "vllm" else None,
        "summary": summary,
        "results": results,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n결과 저장: {out}")
    return exit_code(summary)


def main() -> None:
    sys.exit(asyncio.run(amain(parse_args())))


if __name__ == "__main__":
    main()
