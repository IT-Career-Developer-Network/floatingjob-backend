"""이 import가 Base.metadata에 테이블을 등록합니다 (entity 추가 규칙: docs/conventions.md)."""

from database.entities.post import Post
from database.entities.user import User

__all__ = ["Post", "User"]
