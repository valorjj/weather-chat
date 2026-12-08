"""금칙어 + URL·연락처 유도 필터 (docs/05-design-policy.md §3)."""

import re
from functools import lru_cache
from pathlib import Path

_WORDS_FILE = Path(__file__).with_name("banned_words.txt")

# 금칙어를 부분 문자열로 포함하지만 정상인 단어. 매칭 전에 제거한다.
_SAFE_WORDS = ("시발점", "시발역", "시발지", "시발택시")

_STRIP_RE = re.compile(r"[^0-9a-z가-힣ㄱ-ㅣ]")
_URL_RE = re.compile(
    r"https?|www\.|[a-z0-9]\.(com|net|org|kr|io|me|co|ly|link)\b|[\w.]+@[\w-]+\.",
    re.IGNORECASE,
)
_PHONE_RE = re.compile(r"0\d{1,2}[\s.\-]?\d{3,4}[\s.\-]?\d{4}")
_CONTACT_WORDS = (
    "카톡", "카카오톡", "오픈채팅", "텔레그램", "kakao", "라인아이디", "dm주세요",
)  # fmt: skip


@lru_cache(maxsize=1)
def _banned_words() -> tuple[str, ...]:
    words = []
    for line in _WORDS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words.append(_STRIP_RE.sub("", line.lower()))
    return tuple(w for w in words if w)


def is_allowed(text: str) -> bool:
    """허용되는 문장이면 True."""
    lowered = text.lower()
    if _URL_RE.search(lowered) or _PHONE_RE.search(lowered):
        return False
    normalized = _STRIP_RE.sub("", lowered)
    if any(w in normalized for w in _CONTACT_WORDS):
        return False
    for safe in _SAFE_WORDS:
        normalized = normalized.replace(safe, "")
    return not any(w in normalized for w in _banned_words())
