from datetime import UTC, datetime, timedelta

from admin_api.auth.repository import AdminRepository, SessionRepository
from admin_api.auth.security import (
    generate_session_token,
    hash_session_token,
    verify_password,
)
from database.entities.admin import Admin
from database.session import session_scope

SESSION_TTL = timedelta(hours=12)


class InvalidCredentialsError(Exception):
    pass


class AuthService:
    def login(self, email: str, password: str) -> str:
        """이메일·비밀번호를 검증하고, 세션 토큰(쿠키에 내려줄 원문)을 반환합니다."""
        with session_scope() as session:
            admin = AdminRepository(session).get_by_email(email)
            if admin is None or not verify_password(password, admin.password_hash):
                raise InvalidCredentialsError

            token = generate_session_token()
            SessionRepository(session).create(
                admin_id=admin.id,
                token_hash=hash_session_token(token),
                expires_at=datetime.now(UTC) + SESSION_TTL,
            )
            return token

    def get_current_admin(self, token: str) -> Admin | None:
        with session_scope() as session:
            record = SessionRepository(session).get_valid_by_token_hash(
                hash_session_token(token), datetime.now(UTC)
            )
            if record is None:
                return None
            return AdminRepository(session).get_by_id(record.admin_id)

    def logout(self, token: str) -> None:
        with session_scope() as session:
            SessionRepository(session).delete_by_token_hash(hash_session_token(token))
