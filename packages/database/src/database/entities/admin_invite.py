import uuid
from datetime import datetime

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class AdminInvite(BaseEntity):
    __tablename__ = "admin_invites"

    email: Mapped[str] = mapped_column("email", String(255), nullable=False)
    # 초대 토큰 원문은 이메일/링크로만 전달되고, DB에는 해시만 저장합니다.
    token_hash: Mapped[str] = mapped_column("token_hash", String(64), nullable=False, unique=True)
    # FK를 두지 않습니다 (DSQL 같은 분산 DB는 참조 무결성 검사 비용이 크고,
    # DB 버전업·클라우드 마이그레이션 시 FK 제약이 실패 원인이 되는 경우가 많습니다).
    # invited_by_admin_id는 이미 인증을 통과한 Admin에서만 채워지므로 애플리케이션
    # 레벨에서 무결성이 보장됩니다.
    invited_by_admin_id: Mapped[uuid.UUID] = mapped_column(
        "invited_by_admin_id",
        UUID(as_uuid=True),
        nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(
        "expires_at", TIMESTAMP(timezone=True), nullable=False
    )
