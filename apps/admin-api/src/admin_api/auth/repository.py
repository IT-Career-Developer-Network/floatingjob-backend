import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from database.entities.admin import Admin
from database.entities.admin_session import AdminSession


class AdminRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> Admin | None:
        return self._session.scalar(select(Admin).where(Admin.email == email))

    def get_by_id(self, admin_id: uuid.UUID) -> Admin | None:
        return self._session.get(Admin, admin_id)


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
