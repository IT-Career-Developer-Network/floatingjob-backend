"""비밀번호 해싱, 세션/초대 토큰, TOTP.

세션·초대 토큰은 클라이언트에 원문으로 전달하고, DB에는 sha256 해시만 저장합니다.
비밀번호와 달리 토큰은 이미 256비트 난수라 서버가 직접 검증만 하면 되므로,
비밀번호용 argon2 같은 느린 해시가 아니라 조회용 sha256으로 충분합니다.
"""

import hashlib
import secrets

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# argon2-cffi 기본값(parallelism=4)은 물리 코어 4개를 가정합니다. 이 함수는
# admin-api Lambda(template.local.yaml Globals.Function.MemorySize: 512)에서
# 돌아가는데, AWS Lambda는 1769MB당 vCPU 1개를 배정하므로 512MB에서는 실제
# 가용 코어가 1개 미만입니다. parallelism을 4로 두면 코어가 없는데 스레드만
# 늘려 지연시간만 늘고 의도한 보안 강도도 안 나오므로 parallelism=1로 고정합니다.
# time_cost·memory_cost는 OWASP 권장 최소값(Argon2id, 19MiB/t=2)을 그대로 사용합니다.
# Lambda 메모리를 올리면 parallelism도 같이 재검토해야 합니다.
_password_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

SESSION_COOKIE_NAME = "admin_session"
TOTP_ISSUER = "FloatingJob Admin"


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def totp_provisioning_uri(secret: str, email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=TOTP_ISSUER)


def verify_totp_code(secret: str, code: str) -> bool:
    # valid_window=1: 앞뒤 30초까지 허용해 기기 간 시계 오차를 흡수합니다.
    return pyotp.TOTP(secret).verify(code, valid_window=1)
