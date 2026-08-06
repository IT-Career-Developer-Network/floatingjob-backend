"""비밀번호 해싱과 세션 토큰 생성.

세션 토큰은 클라이언트 쿠키에 원문으로 내려주고, DB에는 sha256 해시만 저장합니다.
비밀번호와 달리 토큰은 이미 256비트 난수라 서버가 직접 검증만 하면 되므로,
비밀번호용 argon2 같은 느린 해시가 아니라 조회용 sha256으로 충분합니다.
"""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_password_hasher = PasswordHasher()

SESSION_COOKIE_NAME = "admin_session"


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
