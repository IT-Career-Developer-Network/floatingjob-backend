"""일반 사용자 객체와 PostgreSQL users 테이블의 매핑."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from database.base import BaseEntity


class User(BaseEntity):
    """인증에 필요한 이메일과 비밀번호 해시만 저장하는 사용자 Entity.

    BaseEntity에서 UUID 기본키와 created_at·updated_at을 물려받습니다.
    """

    __tablename__ = "users"

    # 입력을 소문자로 정규화하고 DB 제약으로 동시 가입까지 중복 방지합니다.
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    # 원본 비밀번호는 저장하지 않고 security.py가 만든 Argon2id 해시만 저장합니다.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
