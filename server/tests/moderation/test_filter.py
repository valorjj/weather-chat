import pytest

from app.moderation.filter import is_allowed


@pytest.mark.parametrize(
    "text",
    [
        "씨발 날씨",
        "씨 발 춥다",
        "ㅅㅂ 비온다",
        "병.신 같은 날씨",
        "http://spam.example 보세요",
        "www.example.net",
        "example.com 접속",
        "카톡 주세요",
        "오픈채팅 들어와요",
        "연락은 010-1234-5678",
        "문의 01012345678",
        "me@example.org",
        "바카라 사이트",
    ],
)
def test_blocked(text):
    assert not is_allowed(text)


@pytest.mark.parametrize(
    "text",
    [
        "오늘 칼바람 장난 아니에요",
        "바람이 쎄요",  # '쎄' 는 욕설 아님
        "시발점에서 버스 탔는데 추워요",  # '시발' 부분 일치 오탐 방지
        "시발역 근처 비가 와요",
        "습도가 높아서 후덥지근해요. 28.5도 정도?",  # 마침표·숫자
        "강남역 2번 출구 우산 필수",
        "지하철 안은 따뜻해요",
        "",
    ],
)
def test_allowed(text):
    assert is_allowed(text)
