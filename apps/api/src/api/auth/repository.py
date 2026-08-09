"""Service가 SQLAlchemy 세부사항을 모르도록 사용자 DB 접근을 분리합니다."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.entities.user import User


class UserRepository:
    """Service가 연 트랜잭션에 참여하도록 전달받은 Session을 사용합니다."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        return self._session.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._session.get(User, user_id)

    def create(self, email: str, password_hash: str) -> User:
        """사용자를 저장 예정 상태로 만들고 DB 기본값을 객체에 반영합니다."""
        user = User(email=email, password_hash=password_hash)
        self._session.add(user)
        # commit 전 SQL을 실행해 UUID와 생성 시각 같은 기본값을 응답 전에 채웁니다.
        self._session.flush()
        return user
