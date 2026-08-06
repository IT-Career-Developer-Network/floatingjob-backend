import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class AdminSession(BaseEntity):
    __tablename__ = "admin_sessions"

    admin_id: Mapped[uuid.UUID] = mapped_column(
        "admin_id",
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="CASCADE"),
        nullable=False,
    )
    # 세션 토큰 원문은 클라이언트 쿠키에만 있고, DB에는 해시만 저장합니다
    # (DB가 유출돼도 세션을 탈취할 수 없게 하기 위해서입니다).
    token_hash: Mapped[str] = mapped_column("token_hash", String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(
        "expires_at", TIMESTAMP(timezone=True), nullable=False
    )
