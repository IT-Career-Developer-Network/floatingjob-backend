"""모든 entity의 공통 베이스 (컬럼/키 규칙은 docs/conventions.md 참조)."""

import uuid
from datetime import datetime
from typing import Any
from uuid import uuid7

from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class BaseEntity(Base):
    __abstract__ = True

    # DeclarativeBase가 인스턴스 변수로 선언한 속성이라 ClassVar(RUF012)와 mypy가 충돌
    __mapper_args__: Any = {"eager_defaults": True}  # noqa: RUF012

    id: Mapped[uuid.UUID] = mapped_column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid7,
    )
    created_at: Mapped[datetime] = mapped_column(
        "created_at",
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        "updated_at",
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
