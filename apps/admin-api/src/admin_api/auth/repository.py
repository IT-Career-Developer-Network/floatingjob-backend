import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from database.entities.admin import Admin
from database.entities.admin_invite import AdminInvite
from database.entities.admin_session import AdminSession


class AdminRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> Admin | None:
        return self._session.scalar(select(Admin).where(Admin.email == email))

    def get_by_id(self, admin_id: uuid.UUID) -> Admin | None:
        return self._session.get(Admin, admin_id)

    def create(self, email: str, password_hash: str) -> Admin:
        record = Admin(email=email, password_hash=password_hash)
        self._session.add(record)
        self._session.flush()
        return record


class SessionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, admin_id: uuid.UUID, token_hash: str, expires_at: datetime) -> AdminSession:
        record = AdminSession(admin_id=admin_id, token_hash=token_hash, expires_at=expires_at)
        self._session.add(record)
        self._session.flush()
        return record

    def get_valid_by_token_hash(self, token_hash: str, now: datetime) -> AdminSession | None:
        return self._session.scalar(
            select(AdminSession).where(
                AdminSession.token_hash == token_hash,
                AdminSession.expires_at > now,
            )
        )

    def delete_by_token_hash(self, token_hash: str) -> None:
        self._session.execute(delete(AdminSession).where(AdminSession.token_hash == token_hash))

    def delete_expired(self, now: datetime) -> None:
        """만료된 세션 row를 정리합니다. 로그아웃하지 않고 방치된 세션은 삭제 API가
        호출될 일이 없으므로, 세션을 만지는 요청(로그인·조회)에 얹어 기회적으로 청소합니다."""
        self._session.execute(delete(AdminSession).where(AdminSession.expires_at <= now))


class InviteRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        email: str,
        token_hash: str,
        invited_by_admin_id: uuid.UUID,
        expires_at: datetime,
    ) -> AdminInvite:
        record = AdminInvite(
            email=email,
            token_hash=token_hash,
            invited_by_admin_id=invited_by_admin_id,
            expires_at=expires_at,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def get_valid_by_token_hash(self, token_hash: str, now: datetime) -> AdminInvite | None:
        return self._session.scalar(
            select(AdminInvite).where(
                AdminInvite.token_hash == token_hash,
                AdminInvite.expires_at > now,
            )
        )

    def delete(self, invite_id: uuid.UUID) -> None:
        self._session.execute(delete(AdminInvite).where(AdminInvite.id == invite_id))
