"""전처리: 공백 정리, 길이 제한, 개인정보 마스킹."""

import re

MASK = "***"

# 휴대폰·유선 전화번호 (하이픈·공백·점 구분 포함)
_PHONE = re.compile(r"(?<!\d)0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}(?!\d)")
# 101동 1203호 / 1203호(호선 제외) / 101동 / 12-3번지
_DONG_HO = re.compile(r"(?<![가-힣])\d{1,4}\s*동(?:\s*\d{1,5}\s*호)?")
_HO = re.compile(r"\d{1,5}\s*호(?!선)")
_BUNJI = re.compile(r"\d{1,5}(?:-\d{1,5})?\s*번지")
# 테헤란로 12길 34 / ○○로 123 / 12길 34
# 숫자 뒤가 온도·시간·수치 단위면 주소가 아니다("영하로 5도", "0도로 3시간째" 오탐 방지).
_NOT_UNIT = r"(?!\d)(?!\s*(?:도|℃|°|시|분|초|%|mm|cm|km|m\b|배|일|주|개월|년))"
_ROAD = re.compile(
    r"[가-힣○]{1,10}(?:대로|로)\s*\d{1,4}"
    + _NOT_UNIT
    + r"(?:-\d{1,4})?(?:\s*번?길)?(?:\s*\d{1,4}(?:-\d{1,4})?)?"
)
_GIL = re.compile(r"\d{1,4}번?길\s*\d{1,4}(?:-\d{1,4})?")


def normalize(text: str, max_len: int) -> str:
    """앞뒤·연속 공백을 정리하고 `max_len`자로 자른다."""
    return re.sub(r"\s+", " ", text).strip()[:max_len].strip()


def mask_pii(text: str) -> str:
    """전화번호·상세 주소 패턴을 `***`로 마스킹한다."""
    for pattern in (_PHONE, _ROAD, _GIL, _DONG_HO, _BUNJI, _HO):
        text = pattern.sub(MASK, text)
    return text
