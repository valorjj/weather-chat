"""scripts/vllm_probe.py 핵심 함수 검증 (mock 제공자, 네트워크 없음)."""

import importlib.util
import json
from pathlib import Path
from typing import get_args

import httpx

from app.harness.providers.mock import MockLLMProvider
from app.harness.schema import GearProp, WeatherMood

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "vllm_probe.py"
spec = importlib.util.spec_from_file_location("vllm_probe", SCRIPT)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_bundled_samples_use_valid_enums():
    samples = probe.load_samples(probe.DEFAULT_SAMPLES, None)
    assert len(samples) >= 20
    for s in samples:
        exp = s.get("expect", {})
        moods = exp.get("mood", [])
        for m in moods if isinstance(moods, list) else [moods]:
            assert m in get_args(WeatherMood)
        for p in exp.get("props_include", []) + exp.get("props_exclude", []):
            assert p in get_args(GearProp)


async def test_run_samples_with_mock():
    samples = [
        {"text": "소나기 와서 우산 필요", "expect": {"mood": "SUDDEN_RAIN"}},
        {"text": "연락 010-1234-5678 비 와요", "expect": {"masked": True}},
        {"text": "영하로 5도래요 춥다", "expect": {"masked": False}},
        {"text": "더워", "expect": {"mood": "UNCLEAR"}},
        {"text": "그냥"},
    ]
    results = await probe.run_samples(samples, MockLLMProvider())
    assert [r["expect_ok"] for r in results] == [True, True, True, False, None]
    assert all(r["raw_valid"] and not r["fallback"] for r in results)
    s = probe.summarize(results)
    assert s["total"] == 5 and s["fallback_rate"] == 0 and s["raw_valid_rate"] == 1
    assert s["expect_judged"] == 4 and s["expect_match_rate"] == 0.75


class _Broken:
    async def generate(self, text, location_hint):
        raise RuntimeError("boom")


async def test_provider_failure_counts_as_fallback():
    results = await probe.run_samples([{"text": "비 와요"}], _Broken())
    assert results[0]["fallback"] and not results[0]["raw_valid"]
    assert "boom" in results[0]["error"]


def test_check_expect_variants():
    r = {"mood": "MILD_OK", "props": ["NONE"], "masked_text": "a", "safety_flag": False}
    assert probe.check_expect({}, r) == (None, [])
    assert probe.check_expect({"mood": ["MILD_OK", "UNCLEAR"]}, r)[0] is True
    ok, fails = probe.check_expect({"props_include": ["UMBRELLA"], "safety_flag": True}, r)
    assert ok is False and len(fails) == 2
    assert probe.check_expect({"props_exclude": ["NONE"]}, r)[0] is False
    assert probe.check_expect({"props_exclude": ["GLOVES"]}, r)[0] is True


def test_percentile_and_summary_empty():
    assert probe.percentile([10, 20, 30, 40], 50) == 20
    assert probe.percentile([10, 20, 30, 40], 95) == 40
    assert probe.percentile([], 50) == 0.0
    assert probe.summarize([])["total"] == 0


def test_exit_codes():
    assert probe.exit_code({"fallback_rate": 0.2}) == 0
    assert probe.exit_code({"fallback_rate": 0.21}) == 1
    assert probe.exit_code({"fallback_rate": 0}, connected=False) == 2


def test_hints():
    assert "--host 0.0.0.0" in " ".join(probe.connect_hint(httpx.ConnectError("x")))
    req = httpx.Request("GET", "http://x")
    err = httpx.HTTPStatusError("e", request=req, response=httpx.Response(401, request=req))
    assert "api-key" in probe.connect_hint(err)[0]
    assert "--served-model-name" in probe.model_hint("a", ["b"])
    assert probe.model_hint("a", ["a"]) is None


async def test_amain_mock_writes_file(tmp_path):
    out = tmp_path / "o.json"
    args = probe.parse_args(["--provider", "mock", "--n", "3", "--out", str(out)])
    assert await probe.amain(args) == 0
    assert json.loads(out.read_text())["summary"]["total"] == 3


async def test_connection_failure_exit_2_and_no_key_leak(capsys):
    key = "secret-key-123"
    args = probe.parse_args(
        ["--base-url", "http://127.0.0.1:9", "--model", "x", "--api-key", key, "--timeout", "1"]
    )
    assert await probe.amain(args) == 2
    assert key not in capsys.readouterr().out
