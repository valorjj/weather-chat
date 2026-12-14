"""헤어스타일(T86, ADR-171) 에셋: 도구 산출물이 저장소 파일과 바이트까지 같고 허용 목록과 맞다."""

import importlib.util
import sys
from pathlib import Path

import pytest

from app.room.wardrobe import WARDROBE_ASSETS

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "tools"
CHAR_DIR = ROOT / "client" / "public" / "assets" / "characters"
HAIR = {k: sexes for k, (part, sexes) in WARDROBE_ASSETS.items() if part == "hair"}
CLIPPED = ("hair_pony", "hair_bun")  # 모자를 쓰면 쓰는 변형(<스타일>_hat)


@pytest.fixture(scope="module")
def tool():
    sys.path.insert(0, str(TOOLS))  # 도구가 형제 모듈(build_character_pixellab 등)을 import 한다
    try:
        spec = importlib.util.spec_from_file_location(
            "build_hair_candidates", TOOLS / "build_hair_candidates.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(TOOLS))
    return mod


def test_generator_reproduces_repo_files_byte_for_byte(tool, tmp_path, monkeypatch):
    monkeypatch.setattr(tool, "OUT", tmp_path)
    tool.build()
    made = {p.relative_to(tmp_path).as_posix() for p in tmp_path.glob("*/*.png")}
    repo = {p.relative_to(CHAR_DIR).as_posix() for p in CHAR_DIR.glob("*/*.png")}
    assert made == repo
    assert len(made) == (7 + len(CLIPPED)) * 8 * 3
    for name in sorted(made):
        assert (tmp_path / name).read_bytes() == (CHAR_DIR / name).read_bytes(), name


def test_allowlist_hair_matches_character_folders():
    assert set(HAIR) == {
        d.name for d in CHAR_DIR.iterdir() if d.is_dir() and not d.name.endswith("_hat")
    }
    assert {k for k in HAIR if HAIR[k] == {"m"}} == {"hair_buzz", "hair_side", "hair_curly"}
    assert {k for k in HAIR if HAIR[k] == {"f"}} == {
        "hair_pony",
        "hair_long",
        "hair_bun",
        "hair_hippie",
    }
    for key, sexes in HAIR.items():
        (sex,) = sexes
        folders = [key, key + "_hat"] if key in CLIPPED else [key]
        for folder in folders:
            for v in range(8):
                for suffix in ("", "_sit", "_sit_n"):
                    assert (CHAR_DIR / folder / f"{sex}_{v}{suffix}.png").is_file(), (
                        folder,
                        v,
                        suffix,
                    )
