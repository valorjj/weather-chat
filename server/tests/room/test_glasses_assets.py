"""안경(T84, ADR-170) 에셋: 생성 도구 산출물이 저장소 파일과 바이트까지 같고 규격을 지킨다."""

import importlib.util
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOOL = ROOT / "tools" / "build_glasses.py"
FACE_DIR = ROOT / "client" / "public" / "assets" / "wardrobe" / "face"
KEYS = ("glasses_round", "glasses_horn", "glasses_sun", "glasses_heart")


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("build_glasses", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rgba(path: Path) -> tuple[int, int, bytes]:
    b = path.read_bytes()
    assert b[24] == 8 and b[25] == 6  # 8비트 RGBA
    w, h = int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    raw = zlib.decompress(b[b.index(b"IDAT") + 4 : b.rindex(b"IEND") - 8])
    stride = w * 4 + 1
    return w, h, b"".join(raw[y * stride + 1 : (y + 1) * stride] for y in range(h))


def test_generator_reproduces_repo_files_byte_for_byte(tool, tmp_path, monkeypatch):
    monkeypatch.setattr(tool, "OUT", tmp_path)
    tool.main()
    made = sorted(p.name for p in tmp_path.glob("*.png"))
    assert made == sorted(p.name for p in FACE_DIR.glob("*.png"))
    assert len(made) == len(KEYS) * 4
    for name in made:
        assert (tmp_path / name).read_bytes() == (FACE_DIR / name).read_bytes(), name


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("kind", "mf")
def test_sheet_layout(key, kind):
    w, h, px = _rgba(FACE_DIR / f"{key}_{kind}.png")
    assert (w, h) == (112, 128)
    row = 112 * 4

    def opaque(r: int, c: int) -> int:
        return sum(
            1 for y in range(32) for x in range(16) if px[(r * 32 + y) * row + (c * 16 + x) * 4 + 3]
        )

    assert opaque(0, 0) > 0  # 정면 대기 그림 있음
    assert all(opaque(3, c) == 0 for c in range(7)), "뒷모습(북쪽) 줄은 비어 있어야 한다"
    sw, sh, _ = _rgba(FACE_DIR / f"{key}_{kind}_sit.png")
    assert (sw, sh) == (16, 32)
    # 뒷모습 앉기는 안 그림(레이어가 숨겨진다)
    assert not (FACE_DIR / f"{key}_{kind}_sit_n.png").exists()


@pytest.mark.parametrize("key", KEYS)
def test_front_is_two_lenses_and_side_is_one(key):
    """정면은 양쪽(좌우 대칭 위치), 옆모습은 한쪽만(왼쪽 보기와 오른쪽 보기는 서로 거울)."""
    _, _, px = _rgba(FACE_DIR / f"{key}_m.png")
    row = 112 * 4

    def cells(r: int, c: int) -> set[tuple[int, int]]:
        return {
            (x, y)
            for y in range(32)
            for x in range(16)
            if px[(r * 32 + y) * row + (c * 16 + x) * 4 + 3]
        }

    front = cells(0, 0)
    assert min(x for x, _ in front) < 8 <= max(x for x, _ in front)  # 양쪽에 걸쳐 있음
    left, right = cells(1, 1), cells(2, 1)
    assert left and right
    # 한쪽 렌즈만: 폭 5 이하
    assert max(x for x, _ in left) - min(x for x, _ in left) <= 4
    assert max(x for x, _ in right) - min(x for x, _ in right) <= 4
