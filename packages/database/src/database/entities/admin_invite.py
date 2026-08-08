import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class AdminInvite(BaseEntity):
    __tablename__ = "admin_invites"

    email: Mapped[str] = mapped_column("email", String(255), nullable=False)
    # 초대 토큰 원문은 이메일/링크로만 전달되고, DB에는 해시만 저장합니다.
    token_hash: Mapped[str] = mapped_column("token_hash", String(64), nullable=False, unique=True)
    invited_by_admin_id: Mapped[uuid.UUID] = mapped_column(
        "invited_by_admin_id",
        UUID(as_uuid=True),
        ForeignKey("admins.id", ondelete="CASCADE"),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        "expires_at", TIMESTAMP(timezone=True), nullable=False
    )
