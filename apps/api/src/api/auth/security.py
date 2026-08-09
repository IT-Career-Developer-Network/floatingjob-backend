"""비밀번호 해시와 사용자용 JWT 발급·검증."""

import os
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from jwt import InvalidTokenError

# 관리자 인증 PR #6에서 512MB Lambda의 실제 가용 코어와 OWASP 최소 구성을
# 검토한 값입니다. API Lambda 메모리를 바꾸면 이 값도 함께 재검토해야 합니다.
_password_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "floatingjob-api"
JWT_AUDIENCE = "floatingjob-users"
ACCESS_TOKEN_TTL = timedelta(minutes=30)


def hash_password(password: str) -> str:
    """가입 비밀번호를 복원용 암호화가 아닌 검증용 Argon2id 해시로 바꿉니다."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """로그인 입력과 저장 해시를 비교하고 형식 오류도 인증 실패로 처리합니다."""
    try:
        return _password_hasher.verify(password_hash, password)
    except VerificationError:
        return False


def _jwt_secret() -> str:
    """코드 밖에서 주입된 JWT 서명키가 최소 운영 조건을 만족하는지 확인합니다."""
    secret = os.environ.get("AUTH_JWT_SECRET")
    if not secret or len(secret) < 32:
        raise RuntimeError("AUTH_JWT_SECRET must be at least 32 characters.")
    return secret


def create_access_token(user_id: uuid.UUID, now: datetime | None = None) -> str:
    """사용자 UUID와 검증 필수 claim을 담은 30분 Access Token을 발급합니다."""
    issued_at = now or datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": issued_at,
            "exp": issued_at + ACCESS_TOKEN_TTL,
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
        },
        _jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> uuid.UUID | None:
    """서명·만료·발급자·대상을 모두 검증하고 사용자 UUID만 반환합니다.

    토큰이 변조됐거나 만료됐거나 필수 claim이 없으면 호출자가 같은 401 응답으로
    처리할 수 있도록 None을 반환합니다.
    """
    try:
        payload = jwt.decode(
            token,
            _jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={"require": ["sub", "iat", "exp", "iss", "aud"]},
        )
        return uuid.UUID(payload["sub"])
    except InvalidTokenError, KeyError, TypeError, ValueError:
        return None
