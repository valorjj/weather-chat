import pytest

from app.harness.preprocess import mask_pii, normalize


def test_normalize_whitespace_and_truncate():
    assert normalize("  오늘   너무\n춥다  ", 120) == "오늘 너무 춥다"
    assert normalize("가" * 200, 120) == "가" * 120


@pytest.mark.parametrize(
    "phone",
    ["010-1234-5678", "010 1234 5678", "010.1234.5678", "01012345678", "02-555-1234"],
)
def test_mask_phone(phone):
    out = mask_pii(f"연락주세요 {phone} 감사")
    assert "***" in out and not any(c.isdigit() for c in out)


@pytest.mark.parametrize(
    "addr",
    ["101동 1203호", "12-3번지", "테헤란로 12길 34", "○○로 12길 34", "역삼로 123"],
)
def test_mask_address(addr):
    out = mask_pii(f"저 {addr} 앞인데 추워요")
    assert addr not in out and "***" in out
    assert not any(c.isdigit() for c in out)
    assert "추워요" in out


def test_no_false_positive_on_plain_weather_text():
    for s in ["기온 5도 습도 80%", "2호선 타는 중 비와요", "역삼1동 바람 세요", "퇴근길 칼바람"]:
        assert mask_pii(s) == s


@pytest.mark.parametrize(
    "text",
    [
        "체감은 영하로 5도 같아요",
        "기온이 0도로 3시간째 그대로",
        "영하로 15℃ 느낌",
        "습도가 90%로 10% 올랐어요",
        "대로 2시간째 막혀요",
    ],
)
def test_no_false_positive_on_temperature_or_time(text):
    # 회귀: 도로명 주소 패턴이 "영하로 5도"를 지워 핵심 날씨 정보가 사라지던 문제
    assert mask_pii(text) == text
