"""이 import가 Base.metadata에 테이블을 등록합니다 (entity 추가 규칙: docs/conventions.md)."""

from database.entities.admin import Admin
from database.entities.admin_invite import AdminInvite
from database.entities.admin_session import AdminSession
from database.entities.post import Post

__all__ = ["Admin", "AdminInvite", "AdminSession", "Post"]
