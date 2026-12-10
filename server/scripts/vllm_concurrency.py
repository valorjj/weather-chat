"""vLLM 동시 제보 처리 측정 (공개 사이트가 아니라 Mac에서 vLLM 을 직접 호출).

사용: cd server && uv run python scripts/vllm_concurrency.py [--levels 1,4,8,12] [--total 24]

동시성 레벨마다, 그 수만큼 `run_harness` 를 한꺼번에 시작하는 '라운드'를 반복한다
(총 --total 건 근처, 라운드 사이 2초 휴식).
건당 지연(타임아웃 시 8초 근처)과 폴백(is_fallback) 비율을 표로 출력한다.
공개 서비스와 같은 vLLM 을 쓰므로 짧게 돌린다. 주소·모델은 출력하지 않는다.
"""

import argparse
import asyncio
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))

from app.config import Settings  # noqa: E402
from app.harness.pipeline import run_harness  # noqa: E402
from app.harness.providers import build_provider  # noqa: E402

SAMPLES = Path(__file__).with_name("probe_samples.json")


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, math.ceil(len(xs) * p) - 1)]


async def one(provider, sample: dict) -> tuple[float, bool]:
    t0 = time.perf_counter()
    hr = await run_harness(
        sample["text"], sample.get("location", "강남역"), provider, rules_backup_enabled=False
    )
    return (time.perf_counter() - t0) * 1000, hr.is_fallback


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", default="1,4,8,12")
    ap.add_argument("--total", type=int, default=24)
    a = ap.parse_args()
    s = Settings(_env_file=SERVER_DIR / ".env", LLM_PROVIDER="vllm")
    provider = build_provider(s)  # LimitedProvider(ADR-036) 포함
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    print(f"timeout={s.VLLM_TIMEOUT_SECONDS}s")
    print("동시 | 건수 | p50 | p95 | max (ms) | 폴백")
    for level in (int(x) for x in a.levels.split(",")):
        rounds = max(1, round(a.total / level))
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
            f"{level:>4} | {len(lat):>4} | {statistics.median(lat):.0f} | {pct(lat, 0.95):.0f} "
            f"| {max(lat):.0f} | {fb}/{len(lat)} ({fb / len(lat):.0%})"
        )


if __name__ == "__main__":
    asyncio.run(main())
