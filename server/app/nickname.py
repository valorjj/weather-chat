"""닉네임 자동 태그 (ADR-029). 표시 이름 = `입력 닉네임#태그`.

태그 = HMAC-SHA256(서버 비밀값, session_id) 16진수 앞 4자리. 비밀값은 로그에 남기지 않는다.
"""

import hashlib
import hmac
import os
import secrets
from pathlib import Path

NICK_MAX = 10
TAG_LEN = 4


def valid_input_nickname(nick: str) -> bool:
    """태그를 뺀 입력 기준 1~10자, '#' 금지(가짜 태그 입력 방지)."""
    return 1 <= len(nick) <= NICK_MAX and "#" not in nick


def load_or_create_secret(configured: str, path: Path) -> bytes:
    """설정값이 있으면 그것을, 없으면 파일에서 읽고(없으면 무작위 생성·저장) 돌려준다."""
    if configured.strip():
        return configured.strip().encode()
    try:
        value = path.read_text(encoding="utf-8").strip()
        if value:
            return value.encode()
    except FileNotFoundError:
        pass
    value = secrets.token_hex(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(value)
    return value.encode()


class NicknameTagger:
    def __init__(self, secret: bytes) -> None:
        self._secret = secret

    def tag(self, session_id: str) -> str:
        digest = hmac.new(self._secret, session_id.encode(), hashlib.sha256).hexdigest()
        return digest[:TAG_LEN]

    def display_name(self, nickname: str, session_id: str) -> str:
        return f"{nickname}#{self.tag(session_id)}"
