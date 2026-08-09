"""Controller와 Repository 사이에서 인증 업무 순서와 트랜잭션을 관리합니다."""

from sqlalchemy.exc import IntegrityError

from api.auth.repository import UserRepository
from api.auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from database.entities.user import User
from database.session import session_scope


class EmailAlreadyExistsError(Exception):
    """정규화된 이메일이 이미 저장돼 회원가입을 계속할 수 없습니다."""


class InvalidCredentialsError(Exception):
    """이메일 또는 비밀번호가 일치하지 않지만 어느 값이 틀렸는지는 숨깁니다."""


class NotAuthenticatedError(Exception):
    """토큰이 없거나 유효하지 않거나 토큰의 사용자가 DB에 없습니다."""


class AuthService:
    """HTTP 표현과 SQLAlchemy 구현을 제외한 인증 업무 흐름을 담당합니다."""

    def signup(self, email: str, password: str) -> User:
        """중복 확인, 비밀번호 해시, 사용자 저장을 한 트랜잭션에서 수행합니다."""
        try:
            with session_scope() as session:
                repository = UserRepository(session)
                if repository.get_by_email(email) is not None:
                    raise EmailAlreadyExistsError
                password_hash = hash_password(password)
                return repository.create(email=email, password_hash=password_hash)
        except IntegrityError as exc:
            # 사전 중복 확인 뒤 동시에 같은 이메일이 저장되는 경쟁 상황도 409로 처리합니다.
            raise EmailAlreadyExistsError from exc

    def login(self, email: str, password: str) -> str:
        """사용자와 비밀번호를 확인한 뒤 해당 UUID의 JWT를 발급합니다."""
        with session_scope() as session:
            user = UserRepository(session).get_by_email(email)
            if user is None or not verify_password(password, user.password_hash):
                raise InvalidCredentialsError
            return create_access_token(user.id)

    def get_current_user(self, token: str) -> User:
        """JWT를 검증한 뒤 DB에도 존재하는 사용자인지 다시 확인합니다."""
        user_id = decode_access_token(token)
        if user_id is None:
            raise NotAuthenticatedError

        with session_scope() as session:
            user = UserRepository(session).get_by_id(user_id)
            if user is None:
                raise NotAuthenticatedError
            return user
