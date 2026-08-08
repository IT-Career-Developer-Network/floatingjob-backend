import uuid
from datetime import UTC, datetime, timedelta

from admin_api.auth.repository import AdminRepository, InviteRepository, SessionRepository
from admin_api.auth.security import (
    generate_token,
    generate_totp_secret,
    hash_password,
    hash_token,
    totp_provisioning_uri,
    verify_password,
    verify_totp_code,
)
from database.entities.admin import Admin
from database.session import session_scope

SESSION_TTL = timedelta(hours=12)
INVITE_TTL = timedelta(days=7)


class InvalidCredentialsError(Exception):
    pass


class TotpNotPendingError(Exception):
    """setup_totp를 먼저 호출하지 않고 confirm_totp를 호출한 경우."""


class InvalidTotpCodeError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass


class InvalidInviteError(Exception):
    pass


class NotAuthenticatedError(Exception):
    """세션 쿠키가 없거나 유효하지 않은 경우."""


class AuthService:
    def login(self, email: str, password: str, totp_code: str | None) -> str:
        """이메일·비밀번호(+TOTP 활성 시 코드)를 검증하고, 세션 토큰을 반환합니다."""
        with session_scope() as session:
            admin = AdminRepository(session).get_by_email(email)
            if admin is None or not verify_password(password, admin.password_hash):
                raise InvalidCredentialsError

            if admin.totp_enabled:
                if not totp_code or not admin.totp_secret:
                    raise InvalidCredentialsError
                if not verify_totp_code(admin.totp_secret, totp_code):
                    raise InvalidCredentialsError

            session_repo = SessionRepository(session)
            # 로그아웃 없이 방치된 세션은 별도로 지울 계기가 없으므로, 새 세션을
            # 만드는 시점에 얹어 만료된 것들을 같이 청소합니다(기회적 정리).
            session_repo.delete_expired(datetime.now(UTC))

            token = generate_token()
            session_repo.create(
                admin_id=admin.id,
                token_hash=hash_token(token),
                expires_at=datetime.now(UTC) + SESSION_TTL,
            )
            return token

    def get_current_admin(self, token: str) -> Admin | None:
        with session_scope() as session:
            record = SessionRepository(session).get_valid_by_token_hash(
                hash_token(token), datetime.now(UTC)
            )
            if record is None:
                return None
            return AdminRepository(session).get_by_id(record.admin_id)

    def logout(self, token: str) -> None:
        with session_scope() as session:
            SessionRepository(session).delete_by_token_hash(hash_token(token))

    def setup_totp(self, admin_id: uuid.UUID) -> tuple[str, str]:
        """새 TOTP 시크릿을 발급해 저장합니다 (confirm_totp 전까지는 로그인에 영향 없음)."""
        with session_scope() as session:
            admin = AdminRepository(session).get_by_id(admin_id)
            if admin is None:
                raise InvalidCredentialsError

            secret = generate_totp_secret()
            admin.totp_secret = secret
            admin.totp_enabled = False
            return secret, totp_provisioning_uri(secret, admin.email)

    def confirm_totp(self, admin_id: uuid.UUID, code: str) -> None:
        with session_scope() as session:
            admin = AdminRepository(session).get_by_id(admin_id)
            if admin is None or not admin.totp_secret:
                raise TotpNotPendingError
            if not verify_totp_code(admin.totp_secret, code):
                raise InvalidTotpCodeError
            admin.totp_enabled = True

    def invite_admin(self, inviter_admin_id: uuid.UUID, email: str) -> str:
        """초대 토큰 원문(이메일 등으로 전달할 값)을 반환합니다."""
        with session_scope() as session:
            if AdminRepository(session).get_by_email(email) is not None:
                raise EmailAlreadyExistsError

            token = generate_token()
            InviteRepository(session).create(
                email=email,
                token_hash=hash_token(token),
                invited_by_admin_id=inviter_admin_id,
                expires_at=datetime.now(UTC) + INVITE_TTL,
            )
            return token

    def accept_invite(self, token: str, password: str) -> None:
        with session_scope() as session:
            invite_repo = InviteRepository(session)
            invite = invite_repo.get_valid_by_token_hash(hash_token(token), datetime.now(UTC))
            if invite is None:
                raise InvalidInviteError

            AdminRepository(session).create(
                email=invite.email, password_hash=hash_password(password)
            )
            # 1회용 토큰이므로 사용 즉시 삭제합니다.
            invite_repo.delete(invite.id)
