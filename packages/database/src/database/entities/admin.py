from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import false

from database.base import BaseEntity


class Admin(BaseEntity):
    __tablename__ = "admins"

    email: Mapped[str] = mapped_column("email", String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column("password_hash", String(255), nullable=False)
    # 등록 중(미확인) 상태에서도 시크릿을 미리 저장해두고, totp_enabled가 True가 될 때만
    # 로그인에서 TOTP를 요구합니다 (등록 확인 전에는 로그인 흐름에 영향 없음).
    totp_secret: Mapped[str | None] = mapped_column("totp_secret", String(64), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(
        "totp_enabled", Boolean, nullable=False, server_default=false()
    )
